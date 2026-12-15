import os, json, re
from dotenv import load_dotenv
load_dotenv()
from .models import Classification

SYSTEM = """You classify inbound messages for Tarnwick Climate Services, a commercial HVAC company in Yorkshire.
Return JSON only with keys: category, service_type, urgency, confidence, extracted, missing_fields, rationale.
category must be one of: new_enquiry, existing_service, emergency_non_customer,
supplier_marketing, tender, job_application, other, uncertain.
service_type should be one of air_conditioning, ventilation, heating, design_build, unknown.
urgency must be routine, urgent, emergency, unknown.
Do not invent budget, address, customer identity, or technical facts.
A breakdown explicitly described as an emergency from a non-customer is emergency_non_customer.
Existing maintenance/service requests are existing_service, not sales leads.
If uncertain, choose uncertain and explain why."""

def _local_classify(subject, body):
    text = f"{subject} {body}".lower()
    category, rationale = "new_enquiry", "Contains a potential request for HVAC work."
    if any(x in text for x in ["unsubscribe", "special offer", "catalogue", "marketing", "promotion"]):
        category, rationale = "supplier_marketing", "Marketing or promotional language detected."
    elif any(x in text for x in ["job application", "cv attached", "curriculum vitae", "vacancy", "applying for"]):
        category, rationale = "job_application", "Recruitment language detected."
    elif any(x in text for x in ["tender alert", "invitation to tender", "itt", "procurement portal"]):
        category, rationale = "tender", "Tender/procurement language detected."
    elif any(x in text for x in ["existing customer", "maintenance visit", "service visit", "invoice query", "our contract", "your engineer"]):
        category, rationale = "existing_service", "Appears to concern an existing customer or service."
    elif any(x in text for x in ["emergency breakdown", "no heating", "system has failed", "urgent breakdown"]):
        category, rationale = "emergency_non_customer", "Potential emergency breakdown; verify customer status and escalate."
    service = "unknown"
    if any(x in text for x in ["air conditioning", "air con", "ac unit", "split system", "cooling"]):
        service = "air_conditioning"
    elif any(x in text for x in ["ventilation", "extract", "fresh air", "air handling"]):
        service = "ventilation"
    elif any(x in text for x in ["heating", "boiler", "heat pump", "radiator"]):
        service = "heating"
    elif any(x in text for x in ["design and build", "design-build", "m&e project"]):
        service = "design_build"
    urgency = "emergency" if category == "emergency_non_customer" else (
        "urgent" if any(x in text for x in ["urgent", "as soon as possible", "within days"]) else "routine")
    missing = []
    for field, present in [
        ("site address/postcode", bool(re.search(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", text, re.I))),
        ("premises type", any(x in text for x in ["office", "warehouse", "shop", "school", "hotel", "restaurant", "factory"])),
        ("existing installation", any(x in text for x in ["currently have", "existing system", "installed", "replace", "upgrade"])),
        ("timescale", any(x in text for x in ["week", "month", "urgent", "by ", "asap", "next year"])),
        ("photos/specifications", any(x in text for x in ["attached", "photo", "picture", "specification"])),
        ("site visit availability", any(x in text for x in ["site visit", "available", "access"])),
    ]:
        if not present: missing.append(field)
    return Classification(
        category=category, service_type=service, urgency=urgency,
        confidence=0.72 if category != "uncertain" else 0.4,
        extracted={"subject": subject},
        missing_fields=missing,
        rationale=rationale + " Local fallback classifier; validate against a labelled test set."
    )

def classify(subject, body):
    key = os.getenv("OPENAI_API_KEY")
    if key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=key)
            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": json.dumps({"subject": subject, "body": body})}
                ],
                temperature=0
            )
            data = json.loads(response.choices[0].message.content)
            return Classification.model_validate(data)
        except Exception as exc:
            fallback = _local_classify(subject, body)
            fallback.rationale += f" AI provider unavailable; fallback used ({type(exc).__name__})."
            return fallback
    return _local_classify(subject, body)
