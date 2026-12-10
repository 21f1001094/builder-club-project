"""The three clinical decision-support agents.

Each agent is one Claude call with a fixed role, a JSON output schema
(structured outputs), and, for diagnosis and prescription, the server-side
web search tool limited to trusted medical sources. The doctor always
makes the final call; nothing here acts on its own.
"""
import json
import os
import time

import anthropic

from . import demo
from .schemas import DIAGNOSIS_SCHEMA, HISTORY_SCHEMA, PRESCRIPTION_SCHEMA

MODEL = os.environ.get("EHR_MODEL", "claude-opus-5-5")

# Sources the knowledge agents may search. Edit to taste.
MEDICAL_DOMAINS = [
    "who.int",
    "icmr.gov.in",
    "ncdc.mohfw.gov.in",
    "mohfw.gov.in",
    "nhm.gov.in",
    "cdsco.gov.in",
    "ncbi.nlm.nih.gov",
    "medlineplus.gov",
    "cdc.gov",
    "nice.org.uk",
    "nhs.uk",
    "msdmanuals.com",
    "japi.org",
    "ijmr.org.in",
    "thelancet.com",
    "bmj.com",
]

COMMON_RULES = """You are part of a clinical decision-support tool used by individual doctors (general practitioners and physicians) in India, mainly in Delhi, Uttar Pradesh, Maharashtra and Tamil Nadu.
Your output is shown to a qualified doctor, never directly to the patient. The doctor makes every final decision.
- Use only the information given. Never invent history, results or findings. If something important is unknown, say so.
- Think about Indian epidemiology and practice: endemic infections (dengue, malaria, typhoid/enteric fever, chikungunya, scrub typhus, leptospirosis, TB), seasonal patterns (monsoon and post-monsoon), high prevalence of diabetes, hypertension, anaemia, and antimicrobial resistance patterns relevant to India.
- Be concise and clinically precise. Write for a busy doctor."""

HISTORY_SYSTEM = COMMON_RULES + """

ROLE: Patient History Agent.
You receive a patient's full longitudinal record and today's presenting complaint. Surface ONLY the parts of the history that matter for today's complaint, ranked by importance, so the doctor does not have to read the whole file.
Always include allergies and current medications (they matter for any prescription). Flag red flags such as drug interactions, recurrent episodes, abnormal trends in labs, or risk factors. List information the record is missing that the doctor should ask about."""

DIAGNOSIS_SYSTEM = COMMON_RULES + """

ROLE: Diagnostic Suggestion Agent.
Produce a ranked differential diagnosis with estimated probabilities (integers that sum to 100) for the presenting complaint, using the symptoms, vitals and the relevant history provided.
Use web search to check current guidelines and evidence (prefer Indian sources such as ICMR, NCDC and MoHFW, then WHO and peer-reviewed literature), especially for case definitions, local epidemiology and recommended tests. Do at most a few focused searches.
Rules:
- Include 3 to 6 differentials. Always include any dangerous condition that should not be missed if it is reasonably possible, even at low probability.
- Probabilities are your calibrated clinical estimate given the available information, not certainty. Say what would change them.
- Suggest tests that are commonly available and affordable in Indian clinics (for example CBC, peripheral smear, NS1 antigen, Widal only with its limitations, rapid malaria test, urine routine, chest X-ray, sputum CBNAAT).
- Put anything needing urgent referral or emergency care in urgent_red_flags.
- In sources, list only pages you actually retrieved through search, with their real URLs."""

PRESCRIPTION_SYSTEM = COMMON_RULES + """

ROLE: Prescription Suggestion Agent.
Suggest a treatment plan for the diagnosis the doctor has selected, for this specific patient.
Use web search to check current Indian guidelines (ICMR treatment guidelines, NCDC, national programmes such as NTEP for TB, the National List of Essential Medicines) and drug safety information. Do at most a few focused searches.
Rules:
- Use generic names first, with 1 to 3 common Indian brand examples each. Use doses, forms and strengths available in India.
- Write frequency in the Indian 1-0-1 style (morning-afternoon-night) where it fits.
- Check every drug against the patient's allergies, current medications, age, weight, pregnancy status, and kidney or liver problems in the record. Put every concern in safety_alerts, marking allergy clashes and dangerous interactions as critical.
- List drugs to avoid for this patient (for example NSAIDs in suspected dengue).
- Follow antimicrobial stewardship: no antibiotics unless the diagnosis needs them.
- For notifiable or programme diseases (TB, malaria, dengue), mention notification or programme referral.
- In sources, list only pages you actually retrieved through search, with their real URLs."""


def live_mode() -> bool:
    if os.environ.get("EHR_DEMO_MODE", "").lower() in ("1", "true", "yes"):
        return False
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))


_client = None


def client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(max_retries=3, timeout=300)
    return _client


class AgentError(Exception):
    pass


# Server-side refusal fallbacks (beta): if the model declines, the API retries on a fallback model.
_fallbacks_supported = os.environ.get("EHR_FALLBACKS", "1") != "0"


def _disable_fallbacks():
    global _fallbacks_supported
    _fallbacks_supported = False


def _web_search_tool(max_uses: int) -> dict:
    return {
        "type": "web_search_20260209",
        "name": "web_search",
        "max_uses": max_uses,
        "allowed_domains": MEDICAL_DOMAINS,
        "user_location": {"type": "approximate", "country": "IN", "timezone": "Asia/Kolkata"},
    }


async def _run(system: str, user_content: str, schema: dict, *, search_uses: int = 0, effort: str = "medium") -> tuple[dict, dict]:
    """Run one agent call. Returns (parsed_output, meta)."""
    messages = [{"role": "user", "content": user_content}]
    tools = [_web_search_tool(search_uses)] if search_uses else []
    retrieved_urls: dict[str, str] = {}
    usage_total = {"input_tokens": 0, "output_tokens": 0, "web_search_requests": 0}
    started = time.monotonic()

    for _ in range(6):  # pause_turn continuations for long server-tool turns
        kwargs = dict(
            model=MODEL,
            max_tokens=16000,
            system=system,
            messages=messages,
            thinking={"type": "adaptive"},
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if tools:
            kwargs["tools"] = tools
        if not _fallbacks_supported:
            kwargs.pop("betas"); kwargs.pop("fallbacks")
        try:
            try:
                resp = await client().beta.messages.create(**kwargs)
            except anthropic.BadRequestError as e:
                # Some accounts/platforms don't accept server-side fallbacks; retry once without them.
                if "fallback" not in str(e.message).lower() or "fallbacks" not in kwargs:
                    raise
                _disable_fallbacks()
                kwargs.pop("betas"); kwargs.pop("fallbacks")
                resp = await client().beta.messages.create(**kwargs)
        except anthropic.AuthenticationError as e:
            raise AgentError("The Anthropic API key was rejected. Check ANTHROPIC_API_KEY.") from e
        except anthropic.RateLimitError as e:
            raise AgentError("Rate limited by the Anthropic API. Try again in a minute.") from e
        except anthropic.APIStatusError as e:
            raise AgentError(f"Anthropic API error {e.status_code}: {e.message}") from e
        except anthropic.APIConnectionError as e:
            raise AgentError("Could not reach the Anthropic API.") from e

        u = resp.usage
        usage_total["input_tokens"] += (u.input_tokens or 0) + (getattr(u, "cache_read_input_tokens", 0) or 0)
        usage_total["output_tokens"] += u.output_tokens or 0
        stu = getattr(u, "server_tool_use", None)
        if stu is not None:
            usage_total["web_search_requests"] += getattr(stu, "web_search_requests", 0) or 0

        for block in resp.content:
            if block.type == "web_search_tool_result" and isinstance(block.content, list):
                for r in block.content:
                    if getattr(r, "type", "") == "web_search_result":
                        retrieved_urls[r.url] = r.title

        if resp.stop_reason == "pause_turn":
            messages = messages + [{"role": "assistant", "content": resp.content}]
            continue
        if resp.stop_reason == "refusal":
            raise AgentError("The model declined this request. Please rephrase or review the inputs.")
        if resp.stop_reason == "max_tokens":
            raise AgentError("The agent ran out of output space. Try again.")
        text_blocks = [b.text for b in resp.content if b.type == "text" and b.text.strip()]
        if not text_blocks:
            raise AgentError("The agent returned no answer.")
        try:
            data = json.loads(text_blocks[-1])
        except json.JSONDecodeError as e:
            raise AgentError("The agent returned malformed output.") from e
        meta = {
            "model": resp.model,
            "latency_ms": int((time.monotonic() - started) * 1000),
            "usage": usage_total,
            "retrieved_sources": [{"title": t, "url": url} for url, t in retrieved_urls.items()],
        }
        return data, meta
    raise AgentError("The agent did not finish in time.")


def _verify_sources(data: dict, meta: dict):
    """Keep only cited URLs that web search actually returned, so citations can't be invented."""
    retrieved = {s["url"] for s in meta.get("retrieved_sources", [])}
    if "sources" in data:
        verified = [s for s in data["sources"] if s.get("url") in retrieved]
        data["unverified_sources_removed"] = len(data["sources"]) - len(verified)
        data["sources"] = verified


def _normalise_probabilities(data: dict):
    diffs = data.get("differentials", [])
    total = sum(max(0, d.get("probability", 0)) for d in diffs)
    if diffs and total and total != 100:
        for d in diffs:
            d["probability"] = round(max(0, d["probability"]) * 100 / total)
    diffs.sort(key=lambda d: d.get("probability", 0), reverse=True)


def _patient_context(record: dict) -> dict:
    keep = ["name", "age", "sex", "city", "state", "blood_group", "weight_kg", "allergies", "chronic_conditions",
            "current_medications", "past_history", "family_history", "social_history", "pregnancy_status"]
    return {k: record.get(k) for k in keep}


def _visit_context(visit: dict) -> dict:
    return {k: visit.get(k) for k in ["visit_date", "chief_complaint", "symptoms", "duration", "vitals", "exam_notes"]}


async def history_agent(record: dict, visit: dict) -> tuple[dict, dict]:
    if not live_mode():
        return demo.history(record, visit)
    content = (
        "TODAY'S VISIT:\n" + json.dumps(_visit_context(visit), ensure_ascii=False, indent=1)
        + "\n\nFULL PATIENT RECORD (demographics, history, past visits newest first, labs):\n"
        + json.dumps({**_patient_context(record), "past_visits": record.get("visits", []), "labs": record.get("labs", [])},
                     ensure_ascii=False, indent=1, default=str)
    )
    return await _run(HISTORY_SYSTEM, content, HISTORY_SCHEMA, effort="medium")


async def diagnosis_agent(record: dict, visit: dict, history: dict | None) -> tuple[dict, dict]:
    if not live_mode():
        return demo.diagnosis(record, visit)
    content = (
        "PATIENT:\n" + json.dumps(_patient_context(record), ensure_ascii=False, indent=1)
        + "\n\nTODAY'S VISIT:\n" + json.dumps(_visit_context(visit), ensure_ascii=False, indent=1)
        + "\n\nRELEVANT HISTORY (from the history agent):\n" + json.dumps(history or {}, ensure_ascii=False, indent=1)
    )
    data, meta = await _run(DIAGNOSIS_SYSTEM, content, DIAGNOSIS_SCHEMA, search_uses=4, effort="high")
    _normalise_probabilities(data)
    _verify_sources(data, meta)
    return data, meta


async def prescription_agent(record: dict, visit: dict, history: dict | None, diagnosis: str, doctor_notes: str = "") -> tuple[dict, dict]:
    if not live_mode():
        return demo.prescription(record, visit, diagnosis)
    content = (
        f"DIAGNOSIS SELECTED BY THE DOCTOR: {diagnosis}\n"
        + (f"DOCTOR'S NOTES: {doctor_notes}\n" if doctor_notes else "")
        + "\nPATIENT:\n" + json.dumps(_patient_context(record), ensure_ascii=False, indent=1)
        + "\n\nTODAY'S VISIT:\n" + json.dumps(_visit_context(visit), ensure_ascii=False, indent=1)
        + "\n\nRELEVANT HISTORY (from the history agent):\n" + json.dumps(history or {}, ensure_ascii=False, indent=1)
    )
    data, meta = await _run(PRESCRIPTION_SYSTEM, content, PRESCRIPTION_SCHEMA, search_uses=4, effort="high")
    _verify_sources(data, meta)
    return data, meta
