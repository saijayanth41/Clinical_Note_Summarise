from pydantic import BaseModel, Field, field_validator


class ClinicalNoteRequest(BaseModel):
    note_text: str = Field(
        ...,
        min_length=10,
        max_length=10000,
        description="Unstructured clinical note text to summarize",
    )

    @field_validator("note_text")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("note_text cannot be empty or whitespace only")
        return stripped

    model_config = {
        "json_schema_extra": {
            "example": {
                "note_text": (
                    "Patient is a 54-year-old male presenting with chest tightness "
                    "and shortness of breath for 2 days. History of hypertension and "
                    "type 2 diabetes. Currently on Metformin 500mg twice daily and "
                    "Lisinopril 10mg once daily. BP 158/92, HR 88. ECG shows "
                    "non-specific ST changes. Plan: admit for monitoring, cardiology "
                    "consult, repeat troponins in 6 hours."
                )
            }
        }
    }
