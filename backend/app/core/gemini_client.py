"""Gemini API client wrapper with structured output validation, bounded retries, and local fallback."""
import json
import logging
import time
from typing import Any, Callable, Dict, Optional, Type, TypeVar
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger("insightflow.gemini")
T = TypeVar("T", bound=BaseModel)


class GeminiClientError(Exception):
    """Raised when Gemini API calls fail or are unavailable."""


class GeminiClient:
    """Managed interface to Google Gen AI SDK with automatic fallback and schema validation."""

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None, local_only: Optional[bool] = None):
        self.api_key = api_key if api_key is not None else settings.gemini_api_key
        self.model_name = model_name or settings.gemini_model
        self.local_only = local_only if local_only is not None else settings.local_only_mode
        self._sdk_client = None
        self._init_sdk()

    def _init_sdk(self) -> None:
        if not self.api_key or self.local_only:
            return
        try:
            from google import genai  # type: ignore
            self._sdk_client = genai.Client(api_key=self.api_key)
        except Exception as exc:
            logger.warning("Google Gen AI SDK not initialized (%s); using REST/fallback pathway.", type(exc).__name__)
            self._sdk_client = None

    @property
    def is_available(self) -> bool:
        return bool(self.api_key) and not self.local_only

    def status_summary(self) -> Dict[str, Any]:
        return {
            "gemini_configured": bool(self.api_key),
            "local_only_mode": self.local_only,
            "active_mode": "gemini_ai" if self.is_available else "deterministic_local",
            "model": self.model_name,
            "sdk_loaded": self._sdk_client is not None,
            "privacy_notice": (
                "Local-only mode active: zero dataset metadata or rows leave this machine."
                if not self.is_available
                else "Gemini mode active: only schema metadata and aggregated summary rows (never raw full tables) are sent."
            ),
        }

    def generate_structured(
        self,
        prompt: str,
        response_schema: Type[T],
        fallback_fn: Callable[[], T],
        max_retries: int = 2,
        simulate_failure: bool = False,
    ) -> tuple[T, Dict[str, Any]]:
        """
        Attempt to generate a structured Pydantic output via Gemini with bounded retries.
        Falls back cleanly to `fallback_fn` when API key is missing, local_only_mode is enabled,
        or an upstream API/quota failure occurs.
        """
        start_ts = time.perf_counter()
        meta: Dict[str, Any] = {
            "provider": "deterministic_local",
            "model": self.model_name,
            "retries": 0,
            "duration_ms": 0.0,
            "fallback_used": True,
            "error": None,
        }

        if simulate_failure:
            meta["error"] = "Simulated Gemini API failure for resilience verification; deterministic fallback engaged."
            result = fallback_fn()
            meta["duration_ms"] = round((time.perf_counter() - start_ts) * 1000, 2)
            return result, meta

        if not self.is_available:
            meta["error"] = (
                "Local-only mode enabled." if self.local_only else "GEMINI_API_KEY not configured; using deterministic local engine."
            )
            result = fallback_fn()
            meta["duration_ms"] = round((time.perf_counter() - start_ts) * 1000, 2)
            return result, meta

        last_err: Optional[str] = None
        for attempt in range(max_retries + 1):
            meta["retries"] = attempt
            try:
                if self._sdk_client is not None:
                    response = self._sdk_client.models.generate_content(
                        model=self.model_name,
                        contents=prompt,
                        config={
                            "response_mime_type": "application/json",
                            "response_schema": response_schema,
                            "temperature": 0.1,
                        },
                    )
                    raw_text = response.text or "{}"
                    parsed = response_schema.model_validate_json(raw_text)
                    meta["provider"] = "gemini_sdk"
                    meta["fallback_used"] = False
                    meta["duration_ms"] = round((time.perf_counter() - start_ts) * 1000, 2)
                    return parsed, meta
                else:
                    raise GeminiClientError("Google Gen AI SDK client unavailable in current environment.")
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {str(exc)[:180]}"
                logger.warning("Gemini attempt %d failed: %s", attempt + 1, last_err)
                time.sleep(0.05 * (attempt + 1))

        meta["error"] = f"Gemini fallback triggered after {max_retries + 1} attempts ({last_err})"
        result = fallback_fn()
        meta["duration_ms"] = round((time.perf_counter() - start_ts) * 1000, 2)
        return result, meta


gemini_client = GeminiClient()
