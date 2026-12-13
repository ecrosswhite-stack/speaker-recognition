"""FastAPI application for speaker recognition service."""

import hmac
import logging

from fastapi import Depends, FastAPI, HTTPException, Request

from speaker_recognition.models import (
    ErrorResponse,
    HealthResponse,
    RecognitionRequest,
    RecognitionResult,
    TrainingRequest,
    TrainingResult,
    config,
)
from speaker_recognition.recognizer import recognizer

_LOGGER = logging.getLogger(__name__)

app = FastAPI(
    title="Speaker Recognition Service",
    description="API for training and recognizing speakers using voice samples",
    version="0.0.0-dev",
)


def _verify_api_token(request: Request) -> None:
    """Require a bearer token when API token auth is enabled.

    Authentication is enforced only if an API token has been configured
    (via the API_TOKEN environment variable or the --api-token option).
    """
    if config.api_token:
        authorization = request.headers.get("Authorization", "")
        expected = f"Bearer {config.api_token}"
        if not hmac.compare_digest(authorization.encode(), expected.encode()):
            raise HTTPException(
                status_code=401, detail="Invalid or missing API token"
            )


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(status="healthy")


@app.post(
    "/train",
    response_model=TrainingResult,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Training"],
    dependencies=[Depends(_verify_api_token)],
)
async def train(request: TrainingRequest) -> TrainingResult:
    """Train the speaker recognition model."""
    try:
        return recognizer.train(request)

    except ValueError as error:
        _LOGGER.error(f"Validation error during training: {error}")
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        _LOGGER.error(f"Error during training: {error}")
        raise HTTPException(status_code=500, detail=str(error))


@app.post(
    "/recognize",
    response_model=RecognitionResult,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Recognition"],
    dependencies=[Depends(_verify_api_token)],
)
async def recognize(request: RecognitionRequest) -> RecognitionResult:
    """Recognize speaker from audio data."""
    try:
        return recognizer.recognize(request)

    except (ValueError, RuntimeError) as error:
        _LOGGER.error(f"Recognition error: {error}")
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        _LOGGER.error(f"Error during recognition: {error}")
        raise HTTPException(status_code=500, detail=str(error))
