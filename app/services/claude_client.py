"""
Isolated wrapper around the Anthropic API.

Nothing outside this module should import anthropic directly.
This makes it easy to swap the LLM provider later or mock in tests.
"""

import logging

import anthropic

from app.config import settings

logger = logging.getLogger(__name__)


class ClaudeClientError(Exception):
    """Raised when the Claude API call fails for any reason."""


class ClaudeClient:
    """
    Thin async wrapper around anthropic.AsyncAnthropic.

    Async is intentional: FastAPI is async-first, and using the sync client
    inside an async route would block the event loop.
    """

    def __init__(self) -> None:
        self._client = anthropic.AsyncAnthropic(
            api_key=settings.anthropic_api_key,
            timeout=settings.request_timeout,
        )
        self.model = settings.claude_model
        self.max_tokens = settings.max_tokens

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """
        Send a messages request to Claude and return the raw text response.

        Raises:
            ClaudeClientError: on any API or network failure.
        """
        try:
            message = await self._client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
            return message.content[0].text

        except anthropic.AuthenticationError as exc:
            logger.error("Claude API authentication failed: %s", exc)
            raise ClaudeClientError("Invalid or missing Anthropic API key") from exc

        except anthropic.RateLimitError as exc:
            logger.warning("Claude API rate limit hit: %s", exc)
            raise ClaudeClientError("Rate limit exceeded — retry after a moment") from exc

        except anthropic.APITimeoutError as exc:
            logger.error("Claude API request timed out after %.1fs", settings.request_timeout)
            raise ClaudeClientError("Claude API request timed out") from exc

        except anthropic.APIStatusError as exc:
            logger.error("Claude API status error %s: %s", exc.status_code, exc.message)
            raise ClaudeClientError(f"Claude API error: {exc.status_code} — {exc.message}") from exc

        except anthropic.APIConnectionError as exc:
            logger.error("Could not reach Claude API: %s", exc)
            raise ClaudeClientError("Could not connect to Claude API") from exc


# Module-level singleton — instantiated once at import time.
# Tests can replace this with a mock without touching the service layer.
claude_client = ClaudeClient()
