from types import SimpleNamespace
from unittest.mock import MagicMock, patch

# The payload contract intentionally repeats the exact BCC list from the worker.
# pylint: disable=duplicate-code,line-too-long
from svc.reservation_delivery import (
    dispatch_reservation_deliveries,
    send_reservation_email,
)


def test_email_worker_completes_email_before_whatsapp_can_be_queued():
    db = MagicMock()
    booking_table = MagicMock()
    pod_table = MagicMock()
    db.table.side_effect = lambda name: pod_table if name == "pods" else booking_table
    job = {
        "id": "job-1",
        "reservation_id": "reservation-1",
        "lease_token": "lease-1",
        "attempts": 1,
    }
    db.rpc.return_value.execute.side_effect = [
        SimpleNamespace(data=0),
        SimpleNamespace(data=[job]),
        SimpleNamespace(data=True),
    ]
    booking_table.select.return_value.eq.return_value.limit.return_value.execute.return_value.data = [
        {
            "id": "reservation-1",
            "pod_id": "pod-1",
            "status": "paid",
            "access_code": "12345",
        }
    ]
    pod_table.select.return_value.eq.return_value.limit.return_value.execute.return_value.data = [
        {"address": "123 Test Lane"}
    ]
    with (
        patch("svc.reservation_delivery.create_supabase_client", return_value=db),
        patch("svc.reservation_delivery.send_reservation_email") as send_email,
    ):
        result = dispatch_reservation_deliveries()
    assert result == {"sent": 1, "failed": 0}
    send_email.assert_called_once()
    assert send_email.call_args.args[0]["pod_address"] == "123 Test Lane"
    pod_table.select.assert_called_once_with("address")
    assert db.rpc.call_args_list[-1].args == (
        "complete_reservation_email",
        {
            "p_job_id": "job-1",
            "p_lease_token": "lease-1",
        },
    )


def test_rescheduled_confirmation_uses_reservation_payload_contract():
    booking = {
        "customer_name": "Ada",
        "customer_email": "ada@example.com",
        "pod_label": "Westfield",
        "start_at": "2026-11-12T12:00:00+00:00",
        "end_at": "2026-11-12T13:15:00+00:00",
        "duration_minutes": 75,
        "amount_pence": 1875,
        "access_code": "00123",
        "rescheduled_at": "2026-11-10T12:00:00+00:00",
    }
    with (
        patch.dict("os.environ", {"RESEND_API_KEY": "test-key"}),
        patch(
            "svc.reservation_delivery.resend.Emails.send",
            return_value={"id": "email-1"},
        ) as send,
        patch(
            "svc.reservation_delivery.render_reservation_email_html",
            return_value="<html>branded</html>",
        ) as render,
    ):
        send_reservation_email(booking)
    render.assert_called_once_with(
        customer_name="Ada",
        pod_label="Westfield",
        date_label="Thu 12 Nov 2026",
        from_label="12:00 PM",
        to_label="01:15 PM",
        duration_label="1 hour 15 minutes",
        amount_label="£18.75",
        access_code="00123",
        pod_address=None,
    )
    send.assert_called_once_with(
        {
            "from": "qwip <hello@qwip.co.uk>",
            "to": ["ada@example.com"],
            "bcc": [
                "hello@qwip.co.uk",
                "zain@qwip.co.uk",
                "stiofan@qwip.co.uk",
                "shreyas@qwip.co.uk",
            ],
            "subject": "Your qwip pod is reserved for Thu 12 Nov 2026",
            "html": "<html>branded</html>",
        }
    )


def test_confirmation_passes_missing_pin_to_template():
    booking = {
        "customer_name": "Ada",
        "customer_email": "ada@example.com",
        "pod_label": "Westfield",
        "start_at": "2026-11-12T12:00:00+00:00",
        "end_at": "2026-11-12T13:00:00+00:00",
        "duration_minutes": 60,
        "amount_pence": 1500,
        "access_code": None,
    }
    with (
        patch.dict("os.environ", {"RESEND_API_KEY": "test-key"}),
        patch(
            "svc.reservation_delivery.resend.Emails.send",
            return_value={"id": "email-1"},
        ),
        patch(
            "svc.reservation_delivery.render_reservation_email_html",
            return_value="<html>fallback</html>",
        ) as render,
    ):
        send_reservation_email(booking)
    assert render.call_args.kwargs["access_code"] is None


def test_email_retry_does_not_log_or_store_pin_from_provider_error(caplog):
    db = MagicMock()
    pin = "00123"
    job = {
        "id": "job-1",
        "reservation_id": "reservation-1",
        "lease_token": "lease-1",
        "attempts": 1,
    }
    db.rpc.return_value.execute.side_effect = [
        SimpleNamespace(data=0),
        SimpleNamespace(data=[job]),
    ]
    db.table.return_value.select.return_value.eq.return_value.limit.return_value.execute.return_value.data = [
        {"id": "reservation-1", "status": "paid", "access_code": pin}
    ]
    with (
        patch("svc.reservation_delivery.create_supabase_client", return_value=db),
        patch(
            "svc.reservation_delivery.send_reservation_email",
            side_effect=RuntimeError(pin),
        ),
    ):
        result = dispatch_reservation_deliveries()

    update = db.table.return_value.update.call_args.args[0]
    assert result == {"sent": 0, "failed": 1}
    assert update["status"] == "pending"
    assert update["last_error"] == "RuntimeError"
    assert pin not in caplog.text
