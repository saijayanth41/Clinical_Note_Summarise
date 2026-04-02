from typing import List
from pydantic import BaseModel, Field


class Medication(BaseModel):
    name: str = Field(..., description="Medication name")
    dosage: str = Field(..., description="Dosage amount (e.g. '500mg'); empty string if unknown")
    frequency: str = Field(..., description="Frequency (e.g. 'twice daily'); empty string if unknown")


class ModelInfo(BaseModel):
    provider: str = Field(default="anthropic", description="LLM provider")
    model: str = Field(..., description="Model ID used for inference")
    prompt_version: str = Field(..., description="Version of the prompt template used")


class ClinicalSummaryResponse(BaseModel):
    request_id: str = Field(..., description="Unique ID for this request, used for tracing")
    summary: str = Field(..., description="2–3 sentence clinical summary")
    diagnosis: List[str] = Field(default_factory=list, description="Diagnoses explicitly mentioned in the note")
    medications: List[Medication] = Field(default_factory=list, description="Medications with dosage and frequency")
    follow_up_actions: List[str] = Field(default_factory=list, description="Recommended follow-up steps")
    red_flags: List[str] = Field(default_factory=list, description="Urgent or high-risk clinical findings")
    model_info: ModelInfo = Field(..., description="Metadata about the model and prompt used")

    model_config = {
        "json_schema_extra": {
            "example": {
                "request_id": "a3f1c2d4-1234-5678-abcd-ef0123456789",
                "summary": "54-year-old male with hypertension and type 2 diabetes presenting with chest tightness and dyspnea. ECG shows non-specific ST changes. Admitted for cardiac monitoring and cardiology consult.",
                "diagnosis": ["Hypertension", "Type 2 diabetes mellitus", "Possible ACS (rule out)"],
                "medications": [
                    {"name": "Metformin", "dosage": "500mg", "frequency": "twice daily"},
                    {"name": "Lisinopril", "dosage": "10mg", "frequency": "once daily"},
                ],
                "follow_up_actions": [
                    "Cardiology consult",
                    "Repeat troponins in 6 hours",
                    "Continuous cardiac monitoring",
                ],
                "red_flags": [
                    "Non-specific ST changes on ECG",
                    "Elevated blood pressure 158/92",
                ],
                "model_info": {
                    "provider": "anthropic",
                    "model": "claude-3-5-sonnet-20241022",
                    "prompt_version": "v1.0",
                },
            }
        }
    }


class ErrorResponse(BaseModel):
    request_id: str = Field(..., description="Request ID for tracing")
    error: str = Field(..., description="Short error type")
    detail: str = Field(..., description="Human-readable error description")
