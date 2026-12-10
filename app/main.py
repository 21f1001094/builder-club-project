"""FastAPI app: EHR records + the three agents. Run with: uvicorn app.main:app"""
import os
from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import agents, db
from .seed import seed_if_empty

app = FastAPI(title="Candor")
STATIC = os.path.join(os.path.dirname(__file__), "..", "static")


@app.on_event("startup")
def _startup():
    db.init_db()
    seed_if_empty()


# ---------- models ----------
class PatientIn(BaseModel):
    name: str
    age: int | None = None
    sex: str | None = None
    phone: str | None = None
    abha_id: str | None = None
    city: str | None = None
    state: str | None = None
    language: str | None = None
    blood_group: str | None = None
    weight_kg: float | None = None
    allergies: list[str] = []
    chronic_conditions: list[str] = []
    current_medications: list[str] = []
    past_history: list[str] = []
    family_history: str = ""
    social_history: str = ""
    pregnancy_status: str = ""
    consent: bool = Field(False, description="Patient consented to digital record and AI-assisted review (DPDP Act)")


class VisitIn(BaseModel):
    chief_complaint: str
    symptoms: str = ""
    duration: str = ""
    vitals: dict = {}
    exam_notes: str = ""
    entered_by: str = "staff"


class PrescribeIn(BaseModel):
    diagnosis: str
    doctor_notes: str = ""


class FeedbackIn(BaseModel):
    action: str  # accepted | edited | rejected
    note: str = ""


class FinalizeIn(BaseModel):
    final_diagnosis: str
    final_prescription: list[dict] = []
    advice: str = ""
    follow_up: str = ""
    exam_notes: str = ""


# ---------- status ----------
@app.get("/api/status")
def status():
    return {"live": agents.live_mode(), "model": agents.MODEL if agents.live_mode() else "demo-rules"}


# ---------- patients ----------
@app.get("/api/patients")
def list_patients(q: str = ""):
    like = f"%{q}%"
    return db.query("patients", "SELECT * FROM patients WHERE name LIKE ? OR phone LIKE ? OR abha_id LIKE ? ORDER BY name", (like, like, like))


@app.post("/api/patients")
def create_patient(p: PatientIn):
    if not p.consent:
        raise HTTPException(400, "Record the patient's consent before creating a digital record.")
    data = p.model_dump(exclude={"consent"})
    data["consent_at"] = db.now_iso()
    data["created_at"] = db.now_iso()
    pid = db.insert("patients", data)
    return db.get("patients", pid)


@app.get("/api/patients/{pid}")
def get_patient(pid: int):
    rec = db.patient_record(pid)
    if not rec:
        raise HTTPException(404, "Patient not found")
    return rec


# ---------- visits ----------
@app.post("/api/patients/{pid}/visits")
def create_visit(pid: int, v: VisitIn):
    if not db.get("patients", pid):
        raise HTTPException(404, "Patient not found")
    vid = db.insert("visits", {**v.model_dump(), "patient_id": pid, "visit_date": date.today().isoformat(), "status": "open"})
    return db.get("visits", vid)


@app.get("/api/visits/{vid}")
def get_visit(vid: int):
    v = db.get("visits", vid)
    if not v:
        raise HTTPException(404, "Visit not found")
    v["ai_runs"] = db.query("ai_runs", "SELECT * FROM ai_runs WHERE visit_id=? ORDER BY id", (vid,))
    return v


def _load(vid: int):
    v = db.get("visits", vid)
    if not v:
        raise HTTPException(404, "Visit not found")
    rec = db.patient_record(v["patient_id"], exclude_visit_id=vid)
    return v, rec


def _latest_output(vid: int, agent: str):
    rows = db.query("ai_runs", "SELECT * FROM ai_runs WHERE visit_id=? AND agent=? ORDER BY id DESC LIMIT 1", (vid, agent))
    return rows[0]["output"] if rows else None


def _save_run(vid, agent, inp, out, meta):
    rid = db.insert("ai_runs", {
        "visit_id": vid, "agent": agent, "model": meta.get("model"), "mode": "demo" if meta.get("demo") else "live",
        "input": inp, "output": out, "latency_ms": meta.get("latency_ms"), "usage": meta.get("usage"), "created_at": db.now_iso(),
    })
    return {"run_id": rid, "agent": agent, "output": out, "meta": meta}


async def _guard(coro):
    try:
        return await coro
    except agents.AgentError as e:
        raise HTTPException(502, str(e))


@app.post("/api/visits/{vid}/agents/history")
async def run_history(vid: int):
    v, rec = _load(vid)
    out, meta = await _guard(agents.history_agent(rec, v))
    return _save_run(vid, "history", {"visit_id": vid}, out, meta)


@app.post("/api/visits/{vid}/agents/diagnosis")
async def run_diagnosis(vid: int):
    v, rec = _load(vid)
    hist = _latest_output(vid, "history")
    out, meta = await _guard(agents.diagnosis_agent(rec, v, hist))
    return _save_run(vid, "diagnosis", {"visit_id": vid, "used_history": hist is not None}, out, meta)


@app.post("/api/visits/{vid}/agents/prescription")
async def run_prescription(vid: int, body: PrescribeIn):
    v, rec = _load(vid)
    hist = _latest_output(vid, "history")
    out, meta = await _guard(agents.prescription_agent(rec, v, hist, body.diagnosis, body.doctor_notes))
    return _save_run(vid, "prescription", {"visit_id": vid, **body.model_dump()}, out, meta)


@app.post("/api/ai_runs/{rid}/feedback")
def feedback(rid: int, f: FeedbackIn):
    if f.action not in ("accepted", "edited", "rejected"):
        raise HTTPException(400, "action must be accepted, edited or rejected")
    if not db.get("ai_runs", rid):
        raise HTTPException(404, "Run not found")
    db.update("ai_runs", rid, {"doctor_action": f.action, "doctor_note": f.note})
    return {"ok": True}


@app.post("/api/visits/{vid}/finalize")
def finalize(vid: int, f: FinalizeIn):
    if not db.get("visits", vid):
        raise HTTPException(404, "Visit not found")
    db.update("visits", vid, {**f.model_dump(), "status": "closed"})
    return get_visit(vid)


# ---------- frontend ----------
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))
