from svc.reservation_email_template import render_reservation_email_html

DETAILS = {
    "customer_name": "Ada",
    "pod_label": "Westfield",
    "date_label": "Thu 12 Nov 2026",
    "from_label": "12:00 PM",
    "to_label": "01:15 PM",
    "duration_label": "1 hour 15 minutes",
    "amount_label": "£18.75",
}


def test_template_shows_reservation_details_and_pin_with_leading_zeroes():
    markup = render_reservation_email_html(**DETAILS, access_code="00123")

    for value in DETAILS.values():
        assert value in markup
    assert "Your access code" in markup
    assert ">00123</div>" in markup
    assert "Tap this code into the door handle" in markup
    assert "Your access code will be sent" not in markup
    assert "https://maps.app.goo.gl/nb1mJpMrXyXBNwuC7?g_st=ic" in markup
    assert "https://wa.me/447347474059" in markup


def test_template_shows_fallback_when_pin_is_missing():
    for code in (None, ""):
        markup = render_reservation_email_html(**DETAILS, access_code=code)
        assert (
            "Your access code will be sent to you before your session starts." in markup
        )
        assert "Tap this code into the door handle" not in markup


def test_template_escapes_dynamic_values():
    unsafe = '<img src=x onerror="alert(1)">'
    values = dict.fromkeys(DETAILS, unsafe)
    markup = render_reservation_email_html(**values, access_code=unsafe)

    assert unsafe not in markup
    assert markup.count("&lt;img src=x onerror=&quot;alert(1)&quot;&gt;") == 8


def test_other_pod_uses_saved_address_and_maps_search():
    markup = render_reservation_email_html(
        **{**DETAILS, "pod_label": "Test Pod"},
        pod_address="12 Test Lane, London",
    )

    assert "Head to <strong>12 Test Lane, London</strong>" in markup
    assert "query=12%20Test%20Lane%2C%20London" in markup
    assert "The Village" not in markup
    assert "maps.app.goo.gl" not in markup


def test_other_pod_without_address_does_not_claim_westfield_directions():
    markup = render_reservation_email_html(**{**DETAILS, "pod_label": "Test Pod"})

    assert "Reply to this email for directions to your pod." in markup
    assert "The Village" not in markup
    assert "Open in Google Maps" not in markup


def test_other_pod_address_is_escaped_in_text_and_map_link():
    address = '<img src=x onerror="alert(1)">'
    markup = render_reservation_email_html(
        **{**DETAILS, "pod_label": "Test Pod"},
        pod_address=address,
    )

    assert address not in markup
    assert "&lt;img src=x onerror=&quot;alert(1)&quot;&gt;" in markup
    assert "query=%3Cimg%20src%3Dx%20onerror%3D%22alert%281%29%22%3E" in markup
