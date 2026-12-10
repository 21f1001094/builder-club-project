"""SQLite storage. One file, no server. Synthetic data only."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = os.environ.get("EHR_DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "ehr.sqlite3"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age INTEGER,
    sex TEXT,
    phone TEXT,
    abha_id TEXT,
    city TEXT,
    state TEXT,
    language TEXT,
    blood_group TEXT,
    weight_kg REAL,
    allergies TEXT DEFAULT '[]',
    chronic_conditions TEXT DEFAULT '[]',
    current_medications TEXT DEFAULT '[]',
    past_history TEXT DEFAULT '[]',
    family_history TEXT DEFAULT '',
    social_history TEXT DEFAULT '',
    pregnancy_status TEXT DEFAULT '',
    consent_at TEXT,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    visit_date TEXT,
    chief_complaint TEXT,
    symptoms TEXT,
    duration TEXT,
    vitals TEXT DEFAULT '{}',
    entered_by TEXT,
    exam_notes TEXT DEFAULT '',
    final_diagnosis TEXT DEFAULT '',
    final_prescription TEXT DEFAULT '[]',
    advice TEXT DEFAULT '',
    follow_up TEXT DEFAULT '',
    status TEXT DEFAULT 'open'
);
CREATE TABLE IF NOT EXISTS labs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL REFERENCES patients(id),
    test_date TEXT,
    test TEXT,
    value TEXT,
    unit TEXT,
    flag TEXT
);
CREATE TABLE IF NOT EXISTS ai_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER NOT NULL REFERENCES visits(id),
    agent TEXT NOT NULL,
    model TEXT,
    mode TEXT,
    input TEXT,
    output TEXT,
    latency_ms INTEGER,
    usage TEXT,
    doctor_action TEXT,
    doctor_note TEXT,
    created_at TEXT
);
"""

JSON_FIELDS = {
    "patients": ["allergies", "chronic_conditions", "current_medications", "past_history"],
    "visits": ["vitals", "final_prescription"],
    "ai_runs": ["input", "output", "usage"],
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with connect() as c:
        c.executescript(SCHEMA)


def row_to_dict(table: str, row) -> dict:
    if row is None:
        return None
    d = dict(row)
    for f in JSON_FIELDS.get(table, []):
        if d.get(f) is not None:
            try:
                d[f] = json.loads(d[f])
            except (TypeError, json.JSONDecodeError):
                pass
    return d


def insert(table: str, data: dict) -> int:
    data = dict(data)
    for f in JSON_FIELDS.get(table, []):
        if f in data and not isinstance(data[f], str):
            data[f] = json.dumps(data[f], ensure_ascii=False)
    cols = ",".join(data)
    qs = ",".join("?" for _ in data)
    with connect() as c:
        cur = c.execute(f"INSERT INTO {table} ({cols}) VALUES ({qs})", list(data.values()))
        return cur.lastrowid


def update(table: str, row_id: int, data: dict):
    data = dict(data)
    for f in JSON_FIELDS.get(table, []):
        if f in data and not isinstance(data[f], str):
            data[f] = json.dumps(data[f], ensure_ascii=False)
    sets = ",".join(f"{k}=?" for k in data)
    with connect() as c:
        c.execute(f"UPDATE {table} SET {sets} WHERE id=?", [*data.values(), row_id])


def get(table: str, row_id: int) -> dict | None:
    with connect() as c:
        return row_to_dict(table, c.execute(f"SELECT * FROM {table} WHERE id=?", (row_id,)).fetchone())


def query(table: str, sql: str, params=()) -> list[dict]:
    with connect() as c:
        return [row_to_dict(table, r) for r in c.execute(sql, params).fetchall()]


def patient_record(patient_id: int, exclude_visit_id: int | None = None) -> dict | None:
    """Full longitudinal record used as input to the history agent."""
    p = get("patients", patient_id)
    if not p:
        return None
    visits = query("visits", "SELECT * FROM visits WHERE patient_id=? ORDER BY visit_date DESC, id DESC", (patient_id,))
    if exclude_visit_id:
        visits = [v for v in visits if v["id"] != exclude_visit_id]
    labs = query("labs", "SELECT * FROM labs WHERE patient_id=? ORDER BY test_date DESC", (patient_id,))
    p["visits"] = visits
    p["labs"] = labs
    return p
