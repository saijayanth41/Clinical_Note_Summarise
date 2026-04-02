# Clinical Note Summarizer

A production-quality FastAPI service that accepts unstructured clinical notes and returns structured JSON summaries using the Anthropic Claude API.

> **Disclaimer:** This project is for demonstration and portfolio purposes only. It is **not intended for clinical decision-making, diagnosis, or any medical use.**

---

## Architecture

```
clinical-note-summarizer/
├── app/
│   ├── main.py                   # FastAPI app, logging setup, middleware
│   ├── config.py                 # Environment variable handling (pydantic-settings)
│   ├── api/
│   │   └── routes.py             # HTTP endpoints only — no business logic
│   ├── models/
│   │   ├── request_models.py     # ClinicalNoteRequest (Pydantic v2)
│   │   └── response_models.py    # ClinicalSummaryResponse, ErrorResponse
│   └── services/
│       ├── summarizer_service.py # Orchestration: prompt → call → parse → validate
│       ├── claude_client.py      # Isolated async Anthropic API wrapper
│       └── prompt_builder.py     # All prompt logic and versioning
├── tests/
│   └── test_api.py               # pytest suite (Claude API fully mocked)
├── .env.example
├── requirements.txt
├── Dockerfile
└── README.md
```

**Layer responsibilities:**

| Layer | Responsibility |
|---|---|
| `routes.py` | HTTP request/response, status codes, error mapping |
| `summarizer_service.py` | Orchestrate the pipeline, generate request_id |
| `prompt_builder.py` | Build system + user prompts, manage prompt version |
| `claude_client.py` | Make async API call, handle all Anthropic exceptions |
| `models/` | Schema definition and validation via Pydantic |
| `config.py` | Load env vars with defaults, fail fast on missing keys |

---

## Setup

### 1. Clone and enter the project

```bash
git clone <repo-url>
cd clinical-note-summarizer
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set your Anthropic API key:

```
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
```

### 5. Run the server

```bash
uvicorn app.main:app --reload
```

The API is now available at `http://localhost:8000`.

Interactive docs: `http://localhost:8000/docs`

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | — | Your Anthropic API key |
| `CLAUDE_MODEL` | No | `claude-3-5-sonnet-20241022` | Model ID to use |
| `MAX_TOKENS` | No | `1024` | Max tokens in Claude response |
| `REQUEST_TIMEOUT` | No | `30.0` | API timeout in seconds |
| `LOG_LEVEL` | No | `INFO` | Logging level |
| `APP_ENV` | No | `development` | `development` or `production` |

---

## API Endpoints

### `GET /health`

Returns service status.

```json
{"status": "ok", "service": "clinical-note-summarizer"}
```

### `POST /summarize`

Accepts a clinical note and returns a structured summary.

**Request:**

```json
{
  "note_text": "Patient is a 54-year-old male presenting with chest tightness and shortness of breath for 2 days. History of hypertension and type 2 diabetes. Currently on Metformin 500mg twice daily and Lisinopril 10mg once daily. BP 158/92, HR 88. ECG shows non-specific ST changes. Plan: admit for monitoring, cardiology consult, repeat troponins in 6 hours."
}
```

**Response (200):**

```json
{
  "request_id": "a3f1c2d4-1234-5678-abcd-ef0123456789",
  "summary": "54-year-old male with known hypertension and type 2 diabetes presenting with chest tightness and dyspnea. ECG shows non-specific ST changes. Admitted for monitoring with cardiology consult planned.",
  "diagnosis": [
    "Hypertension",
    "Type 2 diabetes mellitus",
    "Possible ACS (rule out)"
  ],
  "medications": [
    {"name": "Metformin", "dosage": "500mg", "frequency": "twice daily"},
    {"name": "Lisinopril", "dosage": "10mg", "frequency": "once daily"}
  ],
  "follow_up_actions": [
    "Cardiology consult",
    "Repeat troponins in 6 hours",
    "Continuous cardiac monitoring"
  ],
  "red_flags": [
    "Non-specific ST changes on ECG",
    "Elevated blood pressure 158/92"
  ],
  "model_info": {
    "provider": "anthropic",
    "model": "claude-3-5-sonnet-20241022",
    "prompt_version": "v1.0"
  }
}
```

**Error Response (502 — Claude API failure):**

```json
{
  "request_id": "a3f1c2d4-...",
  "error": "claude_api_error",
  "detail": "Rate limit exceeded — retry after a moment"
}
```

---

## Running Tests

```bash
pytest tests/ -v
```

All tests mock the Claude API — no API key required, no real calls made.

---

## Docker

**Build:**

```bash
docker build -t clinical-note-summarizer .
```

**Run:**

```bash
docker run -p 8000:8000 --env-file .env clinical-note-summarizer
```

---

## Quick cURL test

```bash
curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{
    "note_text": "Patient is a 54-year-old male with chest tightness for 2 days. History of hypertension. On Lisinopril 10mg daily. BP 158/92. ECG non-specific ST changes. Plan: cardiology consult."
  }'
```

---

## Known Limitations

- **Not for clinical use.** Outputs are AI-generated and may be incomplete or incorrect.
- **No authentication.** Add an API key middleware or OAuth before any real deployment.
- **No rate limiting.** Add a rate limiter (e.g., `slowapi`) before exposing publicly.
- **Prompt injection.** Notes are user input that goes into the LLM prompt. The delimiter and system prompt reduce the risk, but this is not fully mitigated.
- **PHI / HIPAA.** This service does not implement any HIPAA-compliant data handling. Never send real patient data to this service without appropriate safeguards.
