# The supplied email markup keeps its inline styles and required reservation fields.
# pylint: disable=line-too-long,too-many-arguments,too-many-positional-arguments,too-many-locals
import html
from urllib.parse import quote


def render_reservation_email_html(
    customer_name: str,
    pod_label: str,
    date_label: str,
    from_label: str,
    to_label: str,
    duration_label: str,
    amount_label: str,
    access_code: str | None = None,
    pod_address: str | None = None,
) -> str:
    c_name = html.escape(customer_name or "there")
    p_label = html.escape(pod_label or "qwip pod")
    d_label = html.escape(date_label)
    f_label = html.escape(from_label)
    t_label = html.escape(to_label)
    dur_label = html.escape(duration_label)
    amt_label = html.escape(amount_label)

    if pod_label.strip().casefold() in {"westfield", "westfield london"}:
        location_block = """
        <p style="margin:0 0 12px;font-size:15px;line-height:1.7;color:#1f3d32;">Head to <strong>The Village</strong> (Westfield London's luxury shopping area, near Louis Vuitton).</p>
        <p style="margin:0 0 12px;font-size:15px;line-height:1.7;color:#1f3d32;">Find <strong>Lift Lobby 1</strong> and take the lift or escalators down to Level -3.</p>
        <p style="margin:0 0 12px;font-size:15px;line-height:1.7;color:#1f3d32;">You'll find the qwip pod just outside the lifts.</p>
        <p style="margin:0 0 16px;font-size:15px;line-height:1.7;color:#1f3d32;">You can also ask any Westfield staff member, or check the Westfield maps to see where the Multi-Faith Prayer Room is. You'll find our pod right next to it!</p>
        <a href="https://maps.app.goo.gl/nb1mJpMrXyXBNwuC7?g_st=ic" style="font-size:15px;color:#1f3d32;text-decoration:underline;">Open in Google Maps</a>"""
    elif pod_address and pod_address.strip():
        address = pod_address.strip()
        address_escaped = html.escape(address)
        maps_url = html.escape(
            f"https://www.google.com/maps/search/?api=1&query={quote(address, safe='')}",
            quote=True,
        )
        location_block = f"""
        <p style="margin:0 0 16px;font-size:15px;line-height:1.7;color:#1f3d32;">Head to <strong>{address_escaped}</strong>.</p>
        <a href="{maps_url}" style="font-size:15px;color:#1f3d32;text-decoration:underline;">Open in Google Maps</a>"""
    else:
        location_block = """
        <p style="margin:0 0 16px;font-size:15px;line-height:1.7;color:#1f3d32;">Reply to this email for directions to your pod.</p>"""

    if access_code:
        code_escaped = html.escape(str(access_code))
        code_block = f"""
        <div style="margin:24px 0 0 0;padding:20px;border-radius:12px;background:#FDFBF7;border:1px solid #e3ded4;text-align:center;">
          <div style="font-size:12px;letter-spacing:0.08em;text-transform:uppercase;color:#6b7280;margin:0 0 8px 0;">Your access code</div>
          <div style="font-family:'Funnel Display',Helvetica,Arial,sans-serif;font-size:32px;font-weight:600;color:#1f3d32;letter-spacing:0.12em;">{code_escaped}</div>
          <div style="font-size:13px;color:#6b7280;margin:10px 0 0 0;">Tap this code into the door handle when you arrive. Please use the pod only during your reserved time.</div>
        </div>"""
    else:
        code_block = """
        <div style="margin:24px 0 0 0;padding:16px 20px;border-radius:12px;background:#FDFBF7;border:1px solid #e3ded4;">
          <div style="font-size:14px;color:#4b5563;line-height:1.6;">Your access code will be sent to you before your session starts.</div>
        </div>"""

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Your qwip reservation</title>
  <link href="https://fonts.googleapis.com/css2?family=Funnel+Display:wght@400;500;600&family=DM+Sans:wght@400;500;600&display=swap" rel="stylesheet">
</head>
<body style="margin:0;padding:24px 0;background:#FDFBF7;font-family:'DM Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <div style="max-width:560px;margin:0 auto;">
    <div style="text-align:center;padding:0 0 20px 0;">
      <span style="font-family:'Funnel Display',Helvetica,Arial,sans-serif;font-size:26px;font-weight:600;color:#1f3d32;">qwip</span>
    </div>

    <div style="background:#FDFBF7;border:1px solid #e3ded4;border-radius:16px;overflow:hidden;">
      <div style="background:#1f3d32;padding:28px 28px;">
        <h1 style="margin:0;font-family:'Funnel Display',Helvetica,Arial,sans-serif;font-size:24px;font-weight:600;color:#ffffff;line-height:1.3;">
          Your pod is reserved
        </h1>
        <p style="margin:8px 0 0 0;font-size:15px;color:rgba(255,255,255,0.85);">{p_label}</p>
      </div>

      <div style="padding:28px;">
        <p style="margin:0 0 20px 0;font-size:16px;color:#374151;line-height:1.6;">
          Hi {c_name}, your reservation is confirmed! Here are the details:
        </p>

        <table style="width:100%;border-collapse:collapse;font-size:15px;color:#374151;">
          <tr>
            <td style="padding:10px 0;border-bottom:1px solid #eeeae2;color:#6b7280;">Date</td>
            <td style="padding:10px 0;border-bottom:1px solid #eeeae2;text-align:right;font-weight:500;">{d_label}</td>
          </tr>
          <tr>
            <td style="padding:10px 0;border-bottom:1px solid #eeeae2;color:#6b7280;">Time</td>
            <td style="padding:10px 0;border-bottom:1px solid #eeeae2;text-align:right;font-weight:500;">{f_label} - {t_label}</td>
          </tr>
          <tr>
            <td style="padding:10px 0;border-bottom:1px solid #eeeae2;color:#6b7280;">Duration</td>
            <td style="padding:10px 0;border-bottom:1px solid #eeeae2;text-align:right;font-weight:500;">{dur_label}</td>
          </tr>
          <tr>
            <td style="padding:10px 0;color:#6b7280;">Paid</td>
            <td style="padding:10px 0;text-align:right;font-weight:500;">{amt_label}</td>
          </tr>
        </table>

        {code_block}

        <h2 style="margin:28px 0 12px;font-family:'Funnel Display',Helvetica,Arial,sans-serif;font-size:20px;color:#1f3d32;">📍 How to find the qwip pod</h2>
        {location_block}
        <p style="margin:28px 0 16px;font-size:15px;color:#1f3d32;line-height:1.6;">Need help finding us, or have a question about your booking?</p>
        <a href="https://wa.me/447347474059" style="display:inline-block;background:#1f3d32;color:#FDFBF7;padding:14px 24px;border-radius:8px;font-size:15px;font-weight:600;text-decoration:none;">Chat on WhatsApp</a>
        <p style="margin:16px 0 0 0;font-size:13px;color:#1f3d32;">You can also reply to this email.</p>
      </div>
    </div>

    <div style="text-align:center;padding:20px 0 0 0;font-size:12px;color:#9ca3af;">
      qwip.co.uk &middot; hello@qwip.co.uk
    </div>
  </div>
</body>
</html>"""
