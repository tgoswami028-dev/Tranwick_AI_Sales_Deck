import os, sqlite3
from dotenv import load_dotenv
load_dotenv()
from pathlib import Path

DB_PATH = os.getenv("DATABASE_PATH", "tarnwick.db")

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id TEXT PRIMARY KEY, name TEXT NOT NULL,
            email TEXT, phone TEXT, site_postcode TEXT
        );
        CREATE TABLE IF NOT EXISTS enquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT, sender_name TEXT, sender_email TEXT, sender_phone TEXT,
            subject TEXT, body TEXT, category TEXT, service_type TEXT, urgency TEXT,
            confidence REAL, rationale TEXT, assigned_to TEXT, status TEXT,
            customer_match_id TEXT, service_area_status TEXT, missing_fields TEXT,
            estimated_value_gbp REAL, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS drafts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            enquiry_id INTEGER NOT NULL, recipient TEXT, subject TEXT, body TEXT,
            status TEXT DEFAULT 'draft', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(enquiry_id) REFERENCES enquiries(id)
        );
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, enquiry_id INTEGER,
            event TEXT NOT NULL, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        # Fictional seed records for demonstrating safe customer matching.
        con.execute("INSERT OR IGNORE INTO customers VALUES (?,?,?,?,?)",
                    ("CUST-1001", "Northgate Offices Ltd", "facilities@northgate.example",
                     "01130000001", "LS1 4AB"))
        con.execute("INSERT OR IGNORE INTO customers VALUES (?,?,?,?,?)",
                    ("CUST-1002", "Pennine Retail Group", "estates@pennineretail.example",
                     "01130000002", "BD1 1AA"))

def log_event(con, enquiry_id, event, detail=""):
    con.execute("INSERT INTO audit_log(enquiry_id,event,detail) VALUES (?,?,?)",
                (enquiry_id, event, detail))
