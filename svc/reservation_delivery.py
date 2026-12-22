"""Durable email worker for prepaid reservations."""

import logging
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import resend

from svc.database_accessor import create_supabase_client
from svc.reservation_email_template import render_reservation_email_html

logger = logging.getLogger(__name__)
LONDON = ZoneInfo("Europe/London")


def _details(booking: dict) -> dict[str, str | None]:
    start = datetime.fromisoformat(booking["start_at"]).astimezone(LONDON)
    end = datetime.fromisoformat(booking["end_at"]).astimezone(LONDON)
    minutes = int(booking["duration_minutes"])
    hours, remaining_minutes = divmod(minutes, 60)
    duration = f"{hours} hour{'s' if hours != 1 else ''}"
    if remaining_minutes:
        duration += f" {remaining_minutes} minutes"
    return {
        "customer_name": str(booking["customer_name"]),
        "pod_label": str(booking["pod_label"]),
        "date_label": start.strftime("%a %d %b %Y"),
        "from_label": start.strftime("%I:%M %p"),
        "to_label": end.strftime("%I:%M %p"),
        "duration_label": duration,
        "amount_label": f"£{booking['amount_pence'] / 100:.2f}",
        "pod_address": booking.get("pod_address"),
        "access_code": (
            str(booking["access_code"])
            if booking.get("access_code") is not None
            else None
        ),
    }


def send_reservation_email(booking: dict) -> None:
    if not os.getenv("RESEND_API_KEY"):
        raise RuntimeError("RESEND_API_KEY is not configured")
    resend.api_key = os.environ["RESEND_API_KEY"]
    values = _details(booking)
    result = resend.Emails.send(
        {
            "from": "qwip <hello@qwip.co.uk>",
            "to": [booking["customer_email"]],
            "bcc": [
                "hello@qwip.co.uk",
                "zain@qwip.co.uk",
                "stiofan@qwip.co.uk",
                "shreyas@qwip.co.uk",
            ],
            "subject": f"Your qwip pod is reserved for {values['date_label']}",
            "html": render_reservation_email_html(**values),
        }
    )
    if not result.get("id"):
        raise RuntimeError("Email provider did not confirm delivery request")


def dispatch_reservation_deliveries(limit: int = 20) -> dict[str, int]:
    db = create_supabase_client()
    db.rpc("expire_pending_pod_reservations", {}).execute()
    jobs = (
        db.rpc("claim_reservation_delivery_jobs", {"p_limit": limit}).execute().data
        or []
    )
    sent = failed = 0
    for job in jobs:
        booking_rows = (
            db.table("pod_reservations")
            .select("*")
            .eq("id", job["reservation_id"])
            .limit(1)
            .execute()
            .data
        )
        booking = booking_rows[0] if booking_rows else None
        try:
            if not booking or booking["status"] != "paid":
                db.table("reservation_delivery_jobs").update(
                    {"status": "cancelled"}
                ).eq("id", job["id"]).execute()
                continue
            if booking.get("pod_id"):
                pod_rows = (
                    db.table("pods")
                    .select("address")
                    .eq("id", booking["pod_id"])
                    .limit(1)
                    .execute()
                    .data
                )
                booking["pod_address"] = (
                    pod_rows[0].get("address") if pod_rows else None
                )
            send_reservation_email(booking)
            if (
                not db.rpc(
                    "complete_reservation_email",
                    {
                        "p_job_id": job["id"],
                        "p_lease_token": job["lease_token"],
                    },
                )
                .execute()
                .data
            ):
                raise RuntimeError("Email job could not be completed")
            sent += 1
        except Exception as exc:
            error_type = type(exc).__name__
            logger.error(
                "Reservation delivery failed for job %s (%s)", job["id"], error_type
            )
            delay = min(60, 2 ** min(job["attempts"], 6))
            exhausted = job["attempts"] >= 10
            db.table("reservation_delivery_jobs").update(
                {
                    "status": "failed" if exhausted else "pending",
                    "leased_until": None,
                    "due_at": (
                        datetime.now(timezone.utc) + timedelta(minutes=delay)
                    ).isoformat(),
                    "last_error": error_type,
                }
            ).eq("id", job["id"]).eq("lease_token", job["lease_token"]).execute()
            failed += 1
    return {"sent": sent, "failed": failed}
