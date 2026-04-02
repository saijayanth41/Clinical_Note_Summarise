"""
Summarizer service — business logic orchestration.

This layer owns the full summarization pipeline:
  1. Build prompts
  2. Call Claude
  3. Parse and strip the raw response
  4. Validate with Pydantic
  5. Return a typed response

It knows nothing about HTTP; that belongs in routes.py.
"""

import json
import logging
import re
import uuid

from pydantic import ValidationError

from app.config import settings
from app.models.request_models import ClinicalNoteRequest
from app.models.response_models import ClinicalSummaryResponse, ErrorResponse, ModelInfo
from app.services.claude_client import ClaudeClient, ClaudeClientError, claude_client
from app.services.prompt_builder import PROMPT_VERSION, SYSTEM_PROMPT, build_user_prompt

logger = logging.getLogger(__name__)


class SummarizationError(Exception):
    """Raised when summarization fails due to parsing or validation issues."""

    def __init__(self, error_type: str, detail: str) -> None:
        self.error_type = error_type
        self.detail = detail
        super().__init__(detail)


def _strip_json_fences(raw: str) -> str:
    """
    Claude occasionally wraps JSON in markdown code fences.
    Strip them before parsing so json.loads() doesn't choke.

    Handles:
      ```json { ... } ```
      ``` { ... } ```
      Plain JSON (unchanged)
    """
    stripped = raw.strip()
    # Match ```json ... ``` or ``` ... ```
    match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", stripped, re.DOTALL)
    if match:
        return match.group(1).strip()
    return stripped


async def summarize_note(
    request: ClinicalNoteRequest,
    client: ClaudeClient = claude_client,
) -> ClinicalSummaryResponse:
    """
    Run the full summarization pipeline for a clinical note.

    Args:
        request: Validated clinical note request.
        client:  Claude client (injectable for testing).

    Returns:
        ClinicalSummaryResponse with structured fields.

    Raises:
        SummarizationError: if Claude returns unparseable or invalid JSON.
        ClaudeClientError:  if the API call itself fails.
    """
    request_id = str(uuid.uuid4())
    logger.info("Summarization started | request_id=%s", request_id)

    # 1. Build prompts
    user_prompt = build_user_prompt(request.note_text)

    # 2. Call Claude
    try:
        raw_response = await client.complete(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )
    except ClaudeClientError:
        logger.error("Claude API call failed | request_id=%s", request_id)
        raise  # Let the route layer handle the HTTP response

    # 3. Strip markdown fences (common Claude quirk)
    cleaned = _strip_json_fences(raw_response)

    # 4. Parse JSON
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        logger.error(
            "JSON parse failed | request_id=%s | error=%s | preview=%.120s",
            request_id,
            exc,
            cleaned,
        )
        raise SummarizationError(
            error_type="json_parse_error",
            detail="Claude returned a response that could not be parsed as JSON.",
        ) from exc

    # 5. Validate against Pydantic schema
    try:
        response = ClinicalSummaryResponse(
            request_id=request_id,
            summary=parsed.get("summary", ""),
            diagnosis=parsed.get("diagnosis", []),
            medications=parsed.get("medications", []),
            follow_up_actions=parsed.get("follow_up_actions", []),
            red_flags=parsed.get("red_flags", []),
            model_info=ModelInfo(
                provider="anthropic",
                model=settings.claude_model,
                prompt_version=PROMPT_VERSION,
            ),
        )
    except ValidationError as exc:
        logger.error(
            "Response validation failed | request_id=%s | errors=%s",
            request_id,
            exc.errors(),
        )
        raise SummarizationError(
            error_type="schema_validation_error",
            detail="Claude response did not match the expected schema.",
        ) from exc

    logger.info("Summarization completed | request_id=%s", request_id)
    return response


def build_error_response(request_id: str, error_type: str, detail: str) -> ErrorResponse:
    """Construct a standardized error response."""
    return ErrorResponse(
        request_id=request_id,
        error=error_type,
        detail=detail,
    )
