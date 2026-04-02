"""
API test suite.

All tests mock the Claude client — no real API calls are made.
This keeps tests fast, free, and deterministic.

Test coverage:
  - Successful summarization
  - Invalid / too-short input
  - Claude API failure (502)
  - Malformed JSON from LLM (500)
  - JSON wrapped in markdown fences (common Claude quirk)
  - Health endpoint
"""

import json
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.claude_client import ClaudeClientError

client = TestClient(app)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

VALID_NOTE = (
    "Patient is a 54-year-old male with chest tightness and shortness of breath for 2 days. "
    "History of hypertension and type 2 diabetes. Currently on Metformin 500mg twice daily "
    "and Lisinopril 10mg once daily. BP 158/92. ECG shows non-specific ST changes. "
    "Plan: admit for monitoring, cardiology consult, repeat troponins in 6 hours."
)

VALID_CLAUDE_RESPONSE = {
    "summary": "54-year-old male with hypertension and diabetes presenting with chest tightness.",
    "diagnosis": ["Hypertension", "Type 2 diabetes mellitus"],
    "medications": [
        {"name": "Metformin", "dosage": "500mg", "frequency": "twice daily"},
        {"name": "Lisinopril", "dosage": "10mg", "frequency": "once daily"},
    ],
    "follow_up_actions": ["Cardiology consult", "Repeat troponins in 6 hours"],
    "red_flags": ["Non-specific ST changes on ECG", "BP 158/92"],
}


# ---------------------------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------------------------


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# ---------------------------------------------------------------------------
# Successful summarization
# ---------------------------------------------------------------------------


def test_summarize_success():
    with patch(
        "app.services.summarizer_service.claude_client.complete",
        new_callable=AsyncMock,
        return_value=json.dumps(VALID_CLAUDE_RESPONSE),
    ):
        response = client.post("/summarize", json={"note_text": VALID_NOTE})

    assert response.status_code == 200
    data = response.json()

    assert "request_id" in data
    assert data["summary"] != ""
    assert isinstance(data["diagnosis"], list)
    assert len(data["medications"]) == 2
    assert data["medications"][0]["name"] == "Metformin"
    assert isinstance(data["follow_up_actions"], list)
    assert isinstance(data["red_flags"], list)
    assert data["model_info"]["provider"] == "anthropic"
    assert data["model_info"]["prompt_version"] == "v1.0"


def test_summarize_json_wrapped_in_markdown_fences():
    """Claude sometimes wraps JSON in ```json ... ``` — the service must handle this."""
    fenced_response = f"```json\n{json.dumps(VALID_CLAUDE_RESPONSE)}\n```"

    with patch(
        "app.services.summarizer_service.claude_client.complete",
        new_callable=AsyncMock,
        return_value=fenced_response,
    ):
        response = client.post("/summarize", json={"note_text": VALID_NOTE})

    assert response.status_code == 200
    assert response.json()["summary"] != ""


def test_summarize_empty_arrays_when_missing():
    """If the note has no medications or follow-ups, Claude returns empty arrays."""
    sparse_response = {
        "summary": "Patient with mild headache.",
        "diagnosis": ["Tension headache"],
        "medications": [],
        "follow_up_actions": [],
        "red_flags": [],
    }

    with patch(
        "app.services.summarizer_service.claude_client.complete",
        new_callable=AsyncMock,
        return_value=json.dumps(sparse_response),
    ):
        response = client.post(
            "/summarize",
            json={"note_text": "Patient presents with mild headache, no other complaints."},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["medications"] == []
    assert data["follow_up_actions"] == []
    assert data["red_flags"] == []


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------


def test_summarize_rejects_empty_note():
    response = client.post("/summarize", json={"note_text": ""})
    assert response.status_code == 422


def test_summarize_rejects_too_short_note():
    response = client.post("/summarize", json={"note_text": "hi"})
    assert response.status_code == 422


def test_summarize_rejects_missing_field():
    response = client.post("/summarize", json={})
    assert response.status_code == 422


def test_summarize_rejects_note_too_long():
    response = client.post("/summarize", json={"note_text": "x" * 10001})
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Claude API failure
# ---------------------------------------------------------------------------


def test_summarize_returns_502_on_claude_error():
    with patch(
        "app.services.summarizer_service.claude_client.complete",
        new_callable=AsyncMock,
        side_effect=ClaudeClientError("Rate limit exceeded — retry after a moment"),
    ):
        response = client.post("/summarize", json={"note_text": VALID_NOTE})

    assert response.status_code == 502
    data = response.json()
    assert data["error"] == "claude_api_error"
    assert "request_id" in data


# ---------------------------------------------------------------------------
# Malformed JSON from LLM
# ---------------------------------------------------------------------------


def test_summarize_returns_500_on_malformed_json():
    """If Claude returns garbage instead of JSON, we return a controlled 500."""
    with patch(
        "app.services.summarizer_service.claude_client.complete",
        new_callable=AsyncMock,
        return_value="Sorry, I cannot help with that.",
    ):
        response = client.post("/summarize", json={"note_text": VALID_NOTE})

    assert response.status_code == 500
    data = response.json()
    assert data["error"] == "json_parse_error"
    assert "request_id" in data
