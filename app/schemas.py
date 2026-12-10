"""JSON schemas the agents must return (enforced with Claude structured outputs)."""

SOURCE = {
    "type": "object",
    "properties": {"title": {"type": "string"}, "url": {"type": "string"}},
    "required": ["title", "url"],
    "additionalProperties": False,
}

HISTORY_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "2-4 sentence clinical snapshot relevant to today's complaint"},
        "relevant_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "enum": ["condition", "medication", "allergy", "lab", "past_visit", "family", "social", "procedure", "vaccination", "other"]},
                    "item": {"type": "string"},
                    "date": {"type": "string", "description": "Date or period, or empty string if unknown"},
                    "relevance": {"type": "string", "description": "Why this matters for the current complaint"},
                    "importance": {"type": "string", "enum": ["high", "medium", "low"]},
                },
                "required": ["category", "item", "date", "relevance", "importance"],
                "additionalProperties": False,
            },
        },
        "red_flags": {"type": "array", "items": {"type": "string"}},
        "allergies": {"type": "array", "items": {"type": "string"}},
        "current_medications": {"type": "array", "items": {"type": "string"}},
        "missing_information": {"type": "array", "items": {"type": "string"}, "description": "Questions the doctor should ask because the record does not answer them"},
    },
    "required": ["summary", "relevant_items", "red_flags", "allergies", "current_medications", "missing_information"],
    "additionalProperties": False,
}

DIAGNOSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "differentials": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "condition": {"type": "string"},
                    "icd10": {"type": "string"},
                    "probability": {"type": "integer", "description": "Estimated percent, all differentials sum to 100"},
                    "reasoning": {"type": "string"},
                    "supporting_findings": {"type": "array", "items": {"type": "string"}},
                    "against_findings": {"type": "array", "items": {"type": "string"}},
                    "suggested_tests": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["condition", "icd10", "probability", "reasoning", "supporting_findings", "against_findings", "suggested_tests"],
                "additionalProperties": False,
            },
        },
        "urgent_red_flags": {"type": "array", "items": {"type": "string"}, "description": "Findings that need urgent action or referral; empty if none"},
        "questions_to_ask": {"type": "array", "items": {"type": "string"}},
        "examination_focus": {"type": "array", "items": {"type": "string"}},
        "sources": {"type": "array", "items": SOURCE},
        "caveats": {"type": "string"},
    },
    "required": ["differentials", "urgent_red_flags", "questions_to_ask", "examination_focus", "sources", "caveats"],
    "additionalProperties": False,
}

PRESCRIPTION_SCHEMA = {
    "type": "object",
    "properties": {
        "for_diagnosis": {"type": "string"},
        "medications": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "generic_name": {"type": "string"},
                    "indian_brand_examples": {"type": "array", "items": {"type": "string"}},
                    "strength_and_form": {"type": "string"},
                    "dose": {"type": "string"},
                    "frequency": {"type": "string", "description": "e.g. 1-0-1 (morning-afternoon-night) or SOS"},
                    "route": {"type": "string"},
                    "duration": {"type": "string"},
                    "instructions": {"type": "string", "description": "e.g. after food"},
                    "rationale": {"type": "string"},
                    "line": {"type": "string", "enum": ["first_line", "alternative", "adjunct", "symptomatic"]},
                    "in_nlem": {"type": "boolean", "description": "Listed in India's National List of Essential Medicines"},
                },
                "required": ["generic_name", "indian_brand_examples", "strength_and_form", "dose", "frequency", "route", "duration", "instructions", "rationale", "line", "in_nlem"],
                "additionalProperties": False,
            },
        },
        "safety_alerts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "enum": ["critical", "warning", "info"]},
                    "message": {"type": "string"},
                },
                "required": ["severity", "message"],
                "additionalProperties": False,
            },
            "description": "Allergy, interaction, dose, pregnancy, renal/hepatic, or drug-to-avoid alerts",
        },
        "avoid": {"type": "array", "items": {"type": "string"}, "description": "Drugs to avoid for this patient and why"},
        "non_drug_advice": {"type": "array", "items": {"type": "string"}},
        "follow_up": {"type": "string"},
        "referral_criteria": {"type": "array", "items": {"type": "string"}},
        "sources": {"type": "array", "items": SOURCE},
        "caveats": {"type": "string"},
    },
    "required": ["for_diagnosis", "medications", "safety_alerts", "avoid", "non_drug_advice", "follow_up", "referral_criteria", "sources", "caveats"],
    "additionalProperties": False,
}
