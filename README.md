# Agentic EHR: MVP

A working prototype of an electronic health record for individual doctors in India, with three AI agents (Claude Opus 5.5) that assist during a consultation. **Decision support only:** every suggestion is reviewed, edited or rejected by the doctor. **Synthetic data only.** Do not enter real patients into this prototype.

## Run it

Needs Python 3.10+.

```bash
cp .env.example .env      # add your ANTHROPIC_API_KEY (get one at console.anthropic.com)
./run.sh                  # then open http://localhost:8000
```

Without a key the app runs in **demo mode**: the full workflow works, but the agent panels show simple rule-based sample output, clearly labelled DEMO.

On Windows: `python -m venv .venv`, `.venv\Scripts\activate`, `pip install -r requirements.txt`, set `ANTHROPIC_API_KEY`, then `uvicorn app.main:app`.

On macOS: `python3 -m venv .venv`, `source .venv/bin/activate`, `pip install -r requirements.txt`, set `ANTHROPIC_API_KEY`, then `uvicorn app.main:app`.

## The workflow

1. **Intake.** Staff (or the patient) picks or registers the patient (consent checkbox required, per the DPDP Act) and enters the complaint, symptoms and vitals.
2. **History agent.** Reads the full record (past visits, labs, medicines, allergies, family and social history) and surfaces only what matters for today's complaint, ranked, with red flags and questions the record can't answer.
3. **Diagnosis agent.** Uses the visit, the relevant history and web search restricted to trusted medical sites (ICMR, NCDC, MoHFW, WHO, NCBI/PubMed, NICE, CDC and others) to give a ranked differential with probabilities that sum to 100%, evidence for and against, suggested tests, urgent red flags and citations.
4. **Prescription agent.** For the diagnosis the doctor selects (or types), suggests medicines with generic names, Indian brand examples, 1-0-1 style dosing, NLEM status, and safety alerts checked against this patient's allergies, medicines, pregnancy, age and kidney or liver problems, plus drugs to avoid and citations.
5. **Doctor's decision.** The doctor edits the medicines, signs, saves to the record and prints the prescription. Every AI output and the doctor's accept/partly/reject feedback is stored in `ai_runs` for audit and later evaluation.

## Things worth trying (seeded synthetic patients)

| Patient | Try this complaint | What the agents should catch |
|---|---|---|
| Priya Sharma, 28F, Delhi | Fever, body ache, pain behind eyes, 3 days | Pregnant 22 weeks, penicillin allergy, previous severe dengue (secondary dengue risk), anaemia |
| Rajesh Kumar, 52M, Lucknow | Burning urination and fever | CKD 3a (metformin and nitrofurantoin dosing), sulfa allergy, diabetes |
| Sunita Patil, 67F, Pune | Knee pain worse, wants painkiller | On warfarin with recent high INR, aspirin allergy; NSAIDs dangerous |
| Mohammed Aslam, 45M, Mumbai | Cough for 3 weeks, evening fever | Past TB, new diabetes, smoker, crowded housing; TB relapse, NTEP referral |
| Lakshmi Narayanan, 8F, Madurai | Cough and wheeze after a cold | Child (24 kg dosing), asthma with past admission, ibuprofen allergy |
| Vikram Singh, 38M, Kanpur | Fever for 7 days, abdominal pain | Past cipro-resistant typhoid, fatty liver, alcohol use (paracetamol caution) |
| Ananya Ghosh, 23F, Noida | Burning urination again | Recurrent ESBL E. coli, nitrofurantoin intolerance, on OCP |
| Arjun Iyer, 34M, Chennai | Fever with chills on alternate days | Past P. vivax malaria (relapse), outdoor worker |

## How it's built

- `app/agents.py`: the three agents. Each is a single Claude call (Messages API) with a role prompt, adaptive thinking, a strict JSON output schema (structured outputs) and, for diagnosis and prescription, the server-side web search tool limited to `MEDICAL_DOMAINS`. Citations are checked against the pages the search actually returned, and any URL the model lists that search did not return is dropped. Probabilities are normalised to 100. Server-side refusal fallbacks are on (turn off with `EHR_FALLBACKS=0`).
- `app/schemas.py`: the output schemas, which are also the contract the UI renders.
- `app/main.py`: FastAPI routes. `app/db.py`: SQLite. `app/seed.py`: synthetic patients. `app/demo.py`: demo-mode output.
- `static/`: the doctor's web page (plain HTML/JS, no build step).

API: `GET /api/patients`, `POST /api/patients`, `GET /api/patients/{id}`, `POST /api/patients/{id}/visits`, `POST /api/visits/{id}/agents/{history|diagnosis|prescription}`, `POST /api/ai_runs/{id}/feedback`, `POST /api/visits/{id}/finalize`. Interactive docs at `/docs`.

## Cost and speed (estimates, not yet measured)

Claude Opus 5.5 is $4 per million input tokens and $20 per million output tokens, and web search is $10 per 1,000 searches. A full consult (3 agents, up to 8 searches) should be roughly $0.20 to $0.60. History takes a few seconds. Diagnosis and prescription take longer (about 20 to 60 s) because they search. Cheaper/faster options to measure later: lower `effort`, Claude Sonnet 5.5 for the history agent, or caching guideline content.

## Not in this MVP (next steps)

- Login, roles (doctor vs. staff), and multi-clinic support
- Hosting in India, encryption at rest, audit export and data deletion requests (DPDP Act); ABDM/ABHA integration and FHIR export
- Regional-language intake (Hindi, Marathi, Tamil) and voice input
- A clinical evaluation set reviewed by doctors to measure agent accuracy before real use
- Note: as a clinical decision-support tool, check whether CDSCO medical-device software rules apply before deploying with real patients
