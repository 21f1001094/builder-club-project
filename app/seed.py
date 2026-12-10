"""Synthetic patients for the demo. All names, numbers and records are fictional."""
from . import db

PATIENTS = [
    {
        "p": dict(name="Rajesh Kumar", age=52, sex="Male", phone="9000000001", abha_id="91-0000-0000-0001", city="Lucknow", state="Uttar Pradesh",
                  language="Hindi", blood_group="B+", weight_kg=82, allergies=["Sulfonamides (rash, 2019)"],
                  chronic_conditions=["Type 2 diabetes mellitus (since 2016)", "Hypertension (since 2018)", "CKD stage 3a (2025)"],
                  current_medications=["Metformin 1000 mg 1-0-1", "Glimepiride 2 mg 1-0-0", "Telmisartan 40 mg 1-0-0", "Atorvastatin 10 mg 0-0-1"],
                  past_history=["Cholecystectomy 2015"], family_history="Father: MI at 58. Mother: T2DM.",
                  social_history="Shopkeeper. Ex-smoker (quit 2018). Occasional alcohol. Vegetarian."),
        "visits": [
            ("2025-08-14", "Burning micturition, frequency", "Burning urination for 3 days, no fever", "3 days", {"temp_c": 37.2, "bp": "142/88"}, "Uncomplicated UTI", [{"generic_name": "Nitrofurantoin", "dose": "100 mg", "frequency": "1-0-1", "duration": "5 days"}]),
            ("2026-03-02", "Routine diabetes review", "Mild fatigue, tingling in feet", "", {"bp": "148/90", "pulse": 80}, "T2DM with early peripheral neuropathy; CKD 3a noted", [{"generic_name": "Methylcobalamin", "dose": "1500 mcg", "frequency": "1-0-0", "duration": "3 months"}]),
        ],
        "labs": [("2026-03-01", "HbA1c", "8.9", "%", "high"), ("2026-03-01", "Serum creatinine", "1.5", "mg/dL", "high"), ("2026-03-01", "eGFR", "52", "mL/min/1.73m2", "low"),
                 ("2026-03-01", "LDL cholesterol", "118", "mg/dL", "high"), ("2026-03-01", "Urine albumin/creatinine ratio", "64", "mg/g", "high")],
    },
    {
        "p": dict(name="Priya Sharma", age=28, sex="Female", phone="9000000002", abha_id="91-0000-0000-0002", city="New Delhi", state="Delhi",
                  language="Hindi, English", blood_group="O+", weight_kg=61, allergies=["Penicillin (urticaria and lip swelling, 2020)"],
                  chronic_conditions=["Iron deficiency anaemia"], current_medications=["Ferrous ascorbate + folic acid 1-0-0", "Calcium carbonate 500 mg 0-1-0"],
                  past_history=["Dengue fever with thrombocytopenia (platelets 38,000), hospitalised Oct 2024"], pregnancy_status="Pregnant, 22 weeks (G1P0), under antenatal care",
                  family_history="Mother: hypothyroidism.", social_history="Software engineer. Non-smoker. Lives in Dwarka."),
        "visits": [
            ("2024-10-09", "High fever, body ache", "Fever 103°F, retro-orbital pain, rash", "4 days", {"temp_c": 39.4, "bp": "100/68", "pulse": 104}, "Dengue fever with warning signs (admitted)", []),
            ("2026-09-20", "Antenatal check", "Tiredness", "", {"bp": "110/70", "pulse": 88}, "Pregnancy 12 weeks; anaemia", [{"generic_name": "Ferrous ascorbate + folic acid", "dose": "1 tab", "frequency": "1-0-0", "duration": "ongoing"}]),
        ],
        "labs": [("2026-09-19", "Haemoglobin", "9.6", "g/dL", "low"), ("2026-09-19", "TSH", "2.1", "mIU/L", "normal"), ("2024-10-10", "Platelet count", "38000", "/µL", "low"),
                 ("2024-10-10", "Dengue NS1", "Positive", "", "abnormal")],
    },
    {
        "p": dict(name="Arjun Iyer", age=34, sex="Male", phone="9000000003", abha_id="91-0000-0000-0003", city="Chennai", state="Tamil Nadu",
                  language="Tamil, English", blood_group="A+", weight_kg=74, allergies=[], chronic_conditions=[], current_medications=[],
                  past_history=["Plasmodium vivax malaria, 2023 (treated with chloroquine + primaquine)"],
                  family_history="Nothing significant.", social_history="Delivery executive, outdoors most of the day. Smokes 5 cigarettes/day."),
        "visits": [
            ("2023-11-02", "Fever with chills", "Intermittent fever with chills and rigors, every alternate day", "5 days", {"temp_c": 39.0, "pulse": 102}, "P. vivax malaria (smear positive)", [{"generic_name": "Chloroquine", "dose": "per weight", "frequency": "3 days", "duration": "3 days"}, {"generic_name": "Primaquine", "dose": "15 mg", "frequency": "1-0-0", "duration": "14 days"}]),
        ],
        "labs": [("2023-11-02", "Peripheral smear for malaria", "P. vivax seen", "", "abnormal"), ("2023-11-02", "G6PD", "Normal", "", "normal")],
    },
    {
        "p": dict(name="Sunita Patil", age=67, sex="Female", phone="9000000004", abha_id="91-0000-0000-0004", city="Pune", state="Maharashtra",
                  language="Marathi, Hindi", blood_group="AB+", weight_kg=58, allergies=["Aspirin (bronchospasm)"],
                  chronic_conditions=["Atrial fibrillation (2022)", "Hypothyroidism", "Osteoarthritis both knees"],
                  current_medications=["Warfarin 3 mg 0-0-1 (INR target 2-3)", "Metoprolol succinate 25 mg 1-0-0", "Levothyroxine 50 mcg 1-0-0 (empty stomach)"],
                  past_history=["Total hysterectomy 2010"], family_history="Sister: breast cancer.", social_history="Retired teacher. Lives with son. Non-smoker."),
        "visits": [
            ("2026-06-11", "Knee pain", "Bilateral knee pain worse on stairs", "6 months", {"bp": "132/80", "pulse": 76}, "Osteoarthritis knees", [{"generic_name": "Paracetamol", "dose": "650 mg", "frequency": "1-0-1", "duration": "2 weeks"}]),
            ("2026-10-05", "INR check", "Gum bleeding once", "", {"bp": "128/78", "pulse": 72}, "Supratherapeutic INR; warfarin reduced to 3 mg", []),
        ],
        "labs": [("2026-10-05", "INR", "3.8", "", "high"), ("2026-11-02", "INR", "2.6", "", "normal"), ("2026-06-10", "TSH", "3.4", "mIU/L", "normal"),
                 ("2026-06-10", "Serum creatinine", "1.0", "mg/dL", "normal")],
    },
    {
        "p": dict(name="Mohammed Aslam", age=45, sex="Male", phone="9000000005", abha_id="91-0000-0000-0005", city="Mumbai", state="Maharashtra",
                  language="Hindi, Urdu", blood_group="O-", weight_kg=59, allergies=[],
                  chronic_conditions=["Type 2 diabetes mellitus (diagnosed 2026)"], current_medications=["Metformin 500 mg 1-0-1"],
                  past_history=["Pulmonary tuberculosis 2021, completed 6-month DOTS (NTEP), declared cured"],
                  family_history="Brother had TB in 2020.", social_history="Textile worker in Bhiwandi. Smoker, 10 bidis/day. Lives in a crowded chawl."),
        "visits": [
            ("2026-05-18", "Weight loss, increased thirst", "Lost 4 kg in 3 months, polyuria", "3 months", {"bp": "124/80", "weight_kg": 62}, "New-onset T2DM", [{"generic_name": "Metformin", "dose": "500 mg", "frequency": "1-0-1", "duration": "ongoing"}]),
        ],
        "labs": [("2026-05-17", "HbA1c", "9.4", "%", "high"), ("2026-05-17", "Fasting blood sugar", "182", "mg/dL", "high"), ("2021-02-10", "Sputum CBNAAT", "MTB detected, rifampicin sensitive", "", "abnormal")],
    },
    {
        "p": dict(name="Lakshmi Narayanan", age=8, sex="Female", phone="9000000006", abha_id="91-0000-0000-0006", city="Madurai", state="Tamil Nadu",
                  language="Tamil", blood_group="B+", weight_kg=24, allergies=["Ibuprofen (wheeze)"],
                  chronic_conditions=["Mild persistent asthma"], current_medications=["Budesonide 200 mcg inhaler 1-0-1 via spacer", "Salbutamol inhaler SOS"],
                  past_history=["Immunisations up to date per UIP", "Hospitalised for asthma exacerbation, Jan 2026"],
                  family_history="Father: allergic rhinitis.", social_history="Class 3 student. Lives near a highway."),
        "visits": [
            ("2026-01-12", "Breathlessness, wheeze", "Wheeze and cough at night after a cold", "2 days", {"temp_c": 37.8, "resp_rate": 34, "spo2": 92}, "Acute asthma exacerbation (moderate), admitted 2 days", [{"generic_name": "Prednisolone", "dose": "1 mg/kg", "frequency": "1-0-0", "duration": "3 days"}]),
        ],
        "labs": [],
    },
    {
        "p": dict(name="Vikram Singh", age=38, sex="Male", phone="9000000007", abha_id="91-0000-0000-0007", city="Kanpur", state="Uttar Pradesh",
                  language="Hindi", blood_group="A-", weight_kg=77, allergies=[], chronic_conditions=["Alcohol-related fatty liver disease"],
                  current_medications=["Thiamine 100 mg 1-0-0"], past_history=["Enteric fever 2022 (blood culture: S. Typhi, ceftriaxone-sensitive, ciprofloxacin-resistant)"],
                  family_history="", social_history="Truck driver. Drinks alcohol most nights (about 180 ml whisky). Eats outside often."),
        "visits": [
            ("2022-07-21", "Fever, abdominal pain", "Step-ladder fever, constipation", "8 days", {"temp_c": 39.2, "pulse": 88}, "Enteric fever (culture positive)", [{"generic_name": "Ceftriaxone", "dose": "2 g IV", "frequency": "1-0-0", "duration": "14 days"}]),
            ("2026-04-09", "Routine check", "Mild RUQ discomfort", "", {"bp": "138/86"}, "Fatty liver; alcohol cessation advised", []),
        ],
        "labs": [("2026-04-08", "ALT", "96", "U/L", "high"), ("2026-04-08", "AST", "142", "U/L", "high"), ("2026-04-08", "GGT", "210", "U/L", "high"),
                 ("2022-07-22", "Blood culture", "Salmonella Typhi; resistant to ciprofloxacin", "", "abnormal")],
    },
    {
        "p": dict(name="Ananya Ghosh", age=23, sex="Female", phone="9000000008", abha_id="91-0000-0000-0008", city="Noida", state="Uttar Pradesh",
                  language="Bengali, Hindi, English", blood_group="O+", weight_kg=68, allergies=["Nitrofurantoin (nausea, vomiting)"],
                  chronic_conditions=["Polycystic ovary syndrome"], current_medications=["Ethinylestradiol + drospirenone OCP 1-0-0"],
                  past_history=["Recurrent UTI x3 in 2025-2026"], pregnancy_status="Not pregnant (on OCP)",
                  family_history="Mother: T2DM.", social_history="Postgraduate student. Non-smoker."),
        "visits": [
            ("2026-02-03", "Burning urination", "Dysuria, frequency", "2 days", {"temp_c": 37.0}, "Uncomplicated cystitis", [{"generic_name": "Fosfomycin", "dose": "3 g sachet", "frequency": "single dose", "duration": "1 day"}]),
            ("2026-07-15", "Burning urination", "Dysuria, suprapubic pain", "3 days", {"temp_c": 37.4}, "Recurrent cystitis; urine culture E. coli (ESBL)", [{"generic_name": "Fosfomycin", "dose": "3 g", "frequency": "single dose", "duration": "1 day"}]),
        ],
        "labs": [("2026-07-16", "Urine culture", "E. coli >10^5 CFU/mL, ESBL-positive; sensitive to fosfomycin, nitrofurantoin; resistant to ciprofloxacin, cefixime", "", "abnormal")],
    },
]


def seed_if_empty():
    with db.connect() as c:
        if c.execute("SELECT COUNT(*) FROM patients").fetchone()[0]:
            return
    for entry in PATIENTS:
        pid = db.insert("patients", {**entry["p"], "consent_at": db.now_iso(), "created_at": db.now_iso()})
        for d, cc, sym, dur, vit, dx, rx in entry["visits"]:
            db.insert("visits", {"patient_id": pid, "visit_date": d, "chief_complaint": cc, "symptoms": sym, "duration": dur,
                                 "vitals": vit, "final_diagnosis": dx, "final_prescription": rx, "status": "closed", "entered_by": "doctor"})
        for d, t, v, u, f in entry["labs"]:
            db.insert("labs", {"patient_id": pid, "test_date": d, "test": t, "value": v, "unit": u, "flag": f})
