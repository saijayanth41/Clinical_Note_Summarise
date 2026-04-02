"""
Application entry point.

Sets up logging, registers the router, and configures FastAPI metadata.
The lifespan context manager is the correct place for startup/shutdown hooks
(preferred over deprecated @app.on_event in FastAPI 0.95+).
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings


def configure_logging() -> None:
    """
    Structured logging setup.

    Uses a format that is easy to parse in log aggregation tools.
    Clinical note content is never logged — only request IDs and status codes.
    """
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    # Suppress noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown hooks."""
    configure_logging()
    logger = logging.getLogger(__name__)
    logger.info("Clinical Note Summarizer starting up | env=%s", settings.app_env)
    yield
    logger.info("Clinical Note Summarizer shutting down")


app = FastAPI(
    title="Clinical Note Summarizer",
    description=(
        "Accepts unstructured clinical notes and returns structured JSON summaries "
        "using the Anthropic Claude API.\n\n"
        "> **Disclaimer:** This service is for demonstration purposes only and is "
        "**not intended for clinical decision-making**."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — tighten origins in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.app_env == "development" else [],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(router)
