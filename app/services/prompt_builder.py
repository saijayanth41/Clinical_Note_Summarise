"""
Prompt construction for clinical note summarization.

All prompt logic lives here — routes and services never build raw strings.
Bump PROMPT_VERSION whenever the system prompt or schema changes; this
ensures the model_info field in responses reflects the actual prompt used.
"""

PROMPT_VERSION = "v1.0"

# The system prompt is the contract with the model.
# Key design decisions:
# 1. JSON-only output enforced via explicit instruction.
# 2. Anti-hallucination rule prevents invented diagnoses/medications.
# 3. Schema embedded directly so the model knows exactly what to produce.
# 4. Missing data must return empty arrays/strings — never null, never omitted.
SYSTEM_PROMPT = """\
You are a clinical documentation assistant specialized in structured information extraction.

Your task: analyze the clinical note provided by the user and return ONLY a valid JSON object.

STRICT RULES — follow exactly:
1. Return ONLY raw JSON. No markdown, no code fences, no prose, no explanations.
2. Do NOT invent, infer, or hallucinate diagnoses, medications, or treatments.
   Extract only what is explicitly stated in the note.
3. If a field has no data in the note, return an empty array [] or empty string "" — never null, never omit the key.
4. Medication dosage and frequency must come directly from the note; use "" if not stated.
5. Red flags are urgent or high-risk findings (critical vitals, dangerous drug interactions, emergency indicators).

OUTPUT SCHEMA (your response must match this exactly):
{
  "summary": "<2–3 sentence clinical summary>",
  "diagnosis": ["<diagnosis 1>", "<diagnosis 2>"],
  "medications": [
    {
      "name": "<medication name>",
      "dosage": "<dosage or empty string>",
      "frequency": "<frequency or empty string>"
    }
  ],
  "follow_up_actions": ["<action 1>", "<action 2>"],
  "red_flags": ["<flag 1>", "<flag 2>"]
}

If the input does not appear to be a clinical note, return:
{"summary": "Input does not appear to be a clinical note.", "diagnosis": [], "medications": [], "follow_up_actions": [], "red_flags": []}
"""


def build_user_prompt(note_text: str) -> str:
    """
    Wraps the clinical note in a user-turn message.

    The note is placed after a clear delimiter to reduce prompt injection risk —
    any instructions embedded in the note appear after the model has already
    received its schema contract from the system prompt.
    """
    return f"Clinical note to analyze:\n\n---\n{note_text}\n---\n\nReturn the structured JSON now."
