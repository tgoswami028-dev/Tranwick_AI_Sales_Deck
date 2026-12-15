import re
from .models import Classification

def find_customer(con, sender_email, explicit_id=None):
    if explicit_id:
        row = con.execute("SELECT * FROM customers WHERE customer_id=?", (explicit_id,)).fetchone()
        if row: return row
    if sender_email:
        row = con.execute("SELECT * FROM customers WHERE lower(email)=lower(?)", (sender_email.strip(),)).fetchone()
        if row: return row
    return None

def route(classification: Classification, value, distance):
    if classification.category == "existing_service":
        return "Service Desk", "service"
    if classification.category == "emergency_non_customer":
        return "Office Team", "emergency"
    if classification.category != "new_enquiry":
        return None, "non_sales"
    if distance is None:
        return None, "needs_location_check"
    if distance > 60:
        return "Office Team", "outside_service_area"
    if value is not None and value < 5000:
        return "Jo Parfitt", "assigned"
    if classification.service_type == "air_conditioning":
        return "Dana Whitlock", "assigned"
    if classification.service_type in ("ventilation", "heating", "design_build"):
        return "Marek Zielinski", "assigned"
    return None, "needs_manual_assignment"

def make_draft(recipient, sender_name, assigned_to, category, missing, service_area_status):
    name = sender_name or "there"
    if category == "emergency_non_customer":
        body = ("Hello,\n\nThank you for contacting Tarnwick Climate Services. "
                "For emergency breakdown enquiries from non-customers, please call our office on [OFFICE PHONE] "
                "during Monday to Friday, 8am–5pm. We cannot confirm an emergency visit by email.\n\n"
                "Kind regards,\nTarnwick Climate Services")
        subject = "Your message to Tarnwick Climate Services"
    elif category == "existing_service":
        body = ("Hello,\n\nThank you for your message. We have passed this to our service desk, "
                "who handle ongoing maintenance and service queries. The team will review it.\n\n"
                "Kind regards,\nTarnwick Climate Services")
        subject = "Your service enquiry"
    elif service_area_status == "outside_service_area":
        body = ("Hello,\n\nThank you for considering Tarnwick Climate Services. "
                "Unfortunately, the site appears to be outside our usual service area. "
                "Our office team will review your enquiry before confirming next steps.\n\n"
                "Kind regards,\nTarnwick Climate Services")
        subject = "Your enquiry to Tarnwick Climate Services"
    else:
        body = (f"Hello {name},\n\nThank you for contacting Tarnwick Climate Services. "
                f"We have received your enquiry and {assigned_to or 'a member of our team'} will review it.\n\n")
        if missing:
            body += "To help us assess your requirements, could you please share: " + ", ".join(missing) + ".\n\n"
        body += ("This is an acknowledgement only and is not a quotation or confirmation of a site visit. "
                 "A member of our team will be in touch after reviewing the details.\n\n"
                 "Kind regards,\nTarnwick Climate Services")
        subject = "We've received your enquiry"
    return subject, body
