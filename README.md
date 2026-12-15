# Tarnwick AI Sales Desk — prototype

A runnable prototype for central enquiry intake, AI-assisted classification, rule-based routing, duplicate-customer checks, and human-approved email drafts.

## Run locally (Windows)

1. Install Python 3.11+.
2. Extract this ZIP and open a terminal in the `tarnwick_ai_sales_desk` folder.
3. Create and activate a virtual environment:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

4. Optional: copy `.env.example` to `.env` and set `OPENAI_API_KEY`. The app loads this file automatically. Without a key, a local deterministic fallback classifier is used. Alternatively, set environment variables in PowerShell:

```powershell
$env:OPENAI_API_KEY="your-key"
$env:OPENAI_MODEL="gpt-4o-mini"
```

5. Start the app:

```powershell
uvicorn app.main:app --reload
```

6. Open http://127.0.0.1:8000. API documentation is at http://127.0.0.1:8000/docs.

## Demo scenarios

- Air conditioning enquiry, distance 12 miles: routes to Dana Whitlock.
- Heating or ventilation enquiry, distance 12 miles: routes to Marek Zielinski.
- Enquiry with estimated value below £5,000: routes to Jo Parfitt.
- Existing service / maintenance wording: routes to Service Desk.
- Emergency breakdown wording from a non-customer: routes to Office Team and creates a draft with the office phone placeholder. If the sender matches an existing customer, it is routed to the Service Desk instead.
- Distance over 60 miles: routes to office review; no automatic acceptance.
- Missing distance: requires a human location check.
- Matching sender email: matches a seeded existing customer; no new customer is created.

Example API request:

```json
{
  "source": "email",
  "sender_name": "Alex Morgan",
  "sender_email": "alex@example.com",
  "subject": "New split air conditioning installation",
  "body": "We need a split air conditioning system for our office in Leeds. Please provide details.",
  "site_distance_miles": 12
}
```

## Safety and design decisions

- **No customer creation:** the prototype only searches seeded customer records. If no match is found, it records that manual verification is required.
- **No email sending:** outbound messages are stored as drafts. The UI can mark a draft reviewed, but cannot send it.
- **AI is not the source of truth:** AI proposes a category and extracts details; deterministic Python rules control assignment and safeguards.
- **No invented quote or visit time:** draft text contains no prices and does not promise a site visit.
- **Unknown location is not assumed eligible:** missing distance is sent for review. A production version should use a postcode/geocoding service and a validated 60-mile radius calculation.
- **API adapter assumption:** the real job-management API is undocumented. Production integration should be implemented behind an adapter after API documentation, authentication, sandbox access, rate limits and idempotency behaviour are confirmed.
- **Shared mailbox ingestion:** website and reception messages already feed the shared mailbox, so the prototype treats that mailbox as the initial unified intake. Production should also preserve source metadata and use Microsoft Graph/webhooks or a managed connector.
- **Human-in-the-loop:** first-month policy is draft-only. Any later move to automatic sending requires explicit client sign-off and monitoring.

## Important production gaps to close

1. Replace local fallback classification with a tested LLM prompt and labelled evaluation set.
2. Implement Microsoft Graph mailbox ingestion, secure OAuth and webhook renewal.
3. Implement job-management API adapter, customer/site search, lead creation and idempotency keys.
4. Add geocoding and exact distance calculations from Leeds.
5. Add authentication, role-based access, secrets management, encryption, retention controls and audit monitoring.
6. Confirm the office phone number and approved brand voice before using customer drafts.
7. Test edge cases, duplicate messages, attachments, malformed emails, retries and API outages.

## Indicative four-week delivery plan

- Week 1: discovery confirmation, mailbox intake, classification and structured data.
- Week 2: customer matching, routing rules, draft generation and API adapter.
- Week 3: dashboard, exception handling, security and integration tests.
- Week 4: user acceptance testing, training, controlled launch and handover.

## Tests

```powershell
python -m unittest discover -s tests -v
```

This is a demonstration prototype using fictional sample records, not a production-ready system.
