"""
FastAPI route definitions.

This layer handles only HTTP concerns:
  - Request parsing
  - Response shaping
  - HTTP status codes
  - Translating service-layer exceptions into HTTP errors

No business logic lives here.
"""

import logging
import uuid

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from app.models.request_models import ClinicalNoteRequest
from app.models.response_models import ClinicalSummaryResponse, ErrorResponse
from app.services.claude_client import ClaudeClientError
from app.services.summarizer_service import SummarizationError, summarize_note

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/health",
    summary="Health check",
    description="Returns service status. Use this for load balancer or readiness probes.",
    tags=["Health"],
)
async def health_check() -> dict:
    return {"status": "ok", "service": "clinical-note-summarizer"}


@router.post(
    "/summarize",
    response_model=ClinicalSummaryResponse,
    responses={
        422: {"model": ErrorResponse, "description": "Validation error"},
        502: {"model": ErrorResponse, "description": "Claude API failure"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    summary="Summarize clinical note",
    description=(
        "Accepts an unstructured clinical note and returns a structured JSON summary "
        "including diagnosis, medications, follow-up actions, and red flags. "
        "Powered by Claude AI. **Not for clinical decision-making.**"
    ),
    tags=["Summarization"],
)
async def summarize(request: ClinicalNoteRequest) -> ClinicalSummaryResponse:
    """
    POST /summarize

    Accepts a clinical note and returns structured output from Claude.
    """
    # Generate a request_id early so it appears in any error response
    fallback_request_id = str(uuid.uuid4())

    try:
        result = await summarize_note(request)
        return result

    except ClaudeClientError as exc:
        logger.error("Claude API error during summarization: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content=ErrorResponse(
                request_id=fallback_request_id,
                error="claude_api_error",
                detail=str(exc),
            ).model_dump(),
        )

    except SummarizationError as exc:
        logger.error("Summarization error: %s — %s", exc.error_type, exc.detail)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                request_id=fallback_request_id,
                error=exc.error_type,
                detail=exc.detail,
            ).model_dump(),
        )

    except Exception as exc:
        # Catch-all: never let unexpected exceptions expose internals
        logger.exception("Unexpected error during summarization: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                request_id=fallback_request_id,
                error="internal_error",
                detail="An unexpected error occurred. Please try again.",
            ).model_dump(),
        )
