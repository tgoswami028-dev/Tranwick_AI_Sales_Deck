import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from .db import init_db, connect, log_event
from .models import EnquiryIn
from .classifier import classify
from .logic import find_customer, route, make_draft

app = FastAPI(title="Tarnwick AI Sales Desk", version="0.1.0",
              description="Prototype for enquiry triage, routing and human-approved email drafts.")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
def dashboard():
    with open("static/index.html", encoding="utf-8") as f:
        return f.read()

@app.get("/health")
def health():
    return {"status": "ok", "mode": "prototype", "email_sending_enabled": False}

@app.post("/api/enquiries")
def create_enquiry(payload: EnquiryIn):
    result = classify(payload.subject, payload.body)
    with connect() as con:
        customer = find_customer(con, payload.sender_email, payload.existing_customer_id)
        if result.category == "emergency_non_customer" and customer is not None:
            result.category = "existing_service"
            result.rationale += " Existing customer match found; routed to service desk."
        assigned, routing_status = route(result, payload.estimated_value_gbp, payload.site_distance_miles)
        if result.category == "new_enquiry" and customer is None:
            customer_note = "No matching customer found. No customer record was created; human verification required."
        elif customer:
            customer_note = f"Matched existing customer {customer['customer_id']}; no new customer created."
        else:
            customer_note = "No customer creation attempted."
        status = "needs_review" if (result.category == "uncertain" or routing_status in
                 ("needs_location_check", "needs_manual_assignment", "outside_service_area")) else "processed"
        cur = con.execute("""
          INSERT INTO enquiries(source,sender_name,sender_email,sender_phone,subject,body,
          category,service_type,urgency,confidence,rationale,assigned_to,status,customer_match_id,
          service_area_status,missing_fields,estimated_value_gbp)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (payload.source,payload.sender_name,payload.sender_email,payload.sender_phone,
              payload.subject,payload.body,result.category,result.service_type,result.urgency,
              result.confidence,result.rationale,assigned,status,
              customer["customer_id"] if customer else None,routing_status,
              json.dumps(result.missing_fields),payload.estimated_value_gbp))
        enquiry_id = cur.lastrowid
        log_event(con, enquiry_id, "classified", f"{result.category}; confidence={result.confidence}")
        log_event(con, enquiry_id, "customer_check", customer_note)
        log_event(con, enquiry_id, "routing", f"{assigned or 'Unassigned'}; {routing_status}")
        draft_id = None
        if result.category in ("new_enquiry","existing_service","emergency_non_customer"):
            subject, body = make_draft(payload.sender_email, payload.sender_name, assigned,
                                       result.category, result.missing_fields, routing_status)
            dcur = con.execute("INSERT INTO drafts(enquiry_id,recipient,subject,body,status) VALUES(?,?,?,?,?)",
                               (enquiry_id,payload.sender_email,subject,body,"draft_for_human_review"))
            draft_id = dcur.lastrowid
            log_event(con, enquiry_id, "draft_created", f"Draft {draft_id} saved; not sent.")
        return {
            "enquiry_id": enquiry_id, "category": result.category,
            "service_type": result.service_type, "urgency": result.urgency,
            "confidence": result.confidence, "assigned_to": assigned,
            "routing_status": routing_status, "status": status,
            "customer_match_id": customer["customer_id"] if customer else None,
            "customer_safety_note": customer_note,
            "missing_fields": result.missing_fields, "draft_id": draft_id,
            "email_sent": False, "message": "Processed. Any generated email is saved as a draft for human review."
        }

@app.get("/api/enquiries")
def list_enquiries():
    with connect() as con:
        rows = con.execute("SELECT * FROM enquiries ORDER BY id DESC").fetchall()
        return [dict(r) | {"missing_fields": json.loads(r["missing_fields"] or "[]")} for r in rows]

@app.get("/api/drafts")
def list_drafts():
    with connect() as con:
        rows = con.execute("SELECT * FROM drafts ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

@app.post("/api/drafts/{draft_id}/mark-reviewed")
def mark_reviewed(draft_id: int):
    with connect() as con:
        row = con.execute("SELECT * FROM drafts WHERE id=?", (draft_id,)).fetchone()
        if not row: raise HTTPException(404, "Draft not found")
        con.execute("UPDATE drafts SET status='reviewed_ready_for_manual_send' WHERE id=?", (draft_id,))
        log_event(con, row["enquiry_id"], "human_reviewed", "Marked reviewed; sending remains manual and disabled.")
    return {"draft_id": draft_id, "status": "reviewed_ready_for_manual_send", "email_sent": False}

@app.get("/api/audit")
def audit():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM audit_log ORDER BY id DESC").fetchall()]

@app.get("/api/metrics")
def metrics():
    with connect() as con:
        total = con.execute("SELECT COUNT(*) n FROM enquiries").fetchone()["n"]
        drafts = con.execute("SELECT COUNT(*) n FROM drafts").fetchone()["n"]
        unassigned = con.execute("SELECT COUNT(*) n FROM enquiries WHERE assigned_to IS NULL").fetchone()["n"]
        categories = [dict(r) for r in con.execute("SELECT category,COUNT(*) count FROM enquiries GROUP BY category")]
    return {"total_enquiries":total,"drafts_waiting":drafts,"unassigned":unassigned,"categories":categories}
