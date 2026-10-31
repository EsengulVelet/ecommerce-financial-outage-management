"""Stage 3 extension point. Never pass raw Event objects into a classifier."""
from typing import Literal, Protocol

from pydantic import Field

from .models import Contract, Event

SAFE_CODES = {"INSUFFICIENT_FUNDS", "INVALID_PIN", "GATEWAY_TIMEOUT", "INTERNAL_SERVER_ERROR", "SERVICE_UNAVAILABLE"}


class ClassifierInput(Contract):
    operation: Literal["payment"]
    status: Literal["succeeded", "failed"]
    error_code: str | None
    http_status: int | None


class Classification(Contract):
    category: Literal["systemic", "user", "unknown"]
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)
    provider: str = Field(pattern=r"^[a-zA-Z0-9_.-]{1,64}$")
    is_mock: bool
    reason_code: Literal["known_system_error", "known_user_error", "no_error", "unrecognized_error", "classifier_failure"]


class Classifier(Protocol):
    def classify(self, event: ClassifierInput) -> Classification: ...


def masked_event(event: Event) -> dict:
    """Allowlisted structure; discard all free text before persistence/inference.

    Unknown fields are rejected at validation, not copied. Unknown error codes
    are replaced too: identifiers supplied by clients may themselves contain PII.
    """
    result = event.model_dump(mode="json")
    if result["error"]:
        result["error"]["message"] = "[REDACTED]"
        if result["error"]["code"] not in SAFE_CODES:
            result["error"]["code"] = "UNKNOWN_ERROR"
    return result


def classifier_input(masked: dict) -> ClassifierInput:
    error = masked["error"]
    return ClassifierInput(operation=masked["operation"], status=masked["status"],
                           error_code=error["code"] if error else None,
                           http_status=error["http_status"] if error else None)


class MockClassifier:
    def classify(self, event: ClassifierInput) -> Classification:
        category, reason = "unknown", "unrecognized_error"
        if event.status == "succeeded":
            reason = "no_error"
        elif event.error_code in {"INSUFFICIENT_FUNDS", "INVALID_PIN"}:
            category, reason = "user", "known_user_error"
        elif event.error_code in {"GATEWAY_TIMEOUT", "INTERNAL_SERVER_ERROR", "SERVICE_UNAVAILABLE"}:
            category, reason = "systemic", "known_system_error"
        return Classification(category=category, confidence=0.0, provider="stage2-rules-v1",
                              is_mock=True, reason_code=reason)


def classify_safely(classifier: Classifier, event: ClassifierInput) -> Classification:
    try:
        result = classifier.classify(event)
        # Validate even when an adapter returns a dict or an unvalidated instance.
        data = result.model_dump() if isinstance(result, Classification) else result
        return Classification.model_validate(data)
    except Exception:
        # Never expose provider exceptions, prompts, or credentials.
        return Classification(category="unknown", confidence=0.0, provider="fallback",
                              is_mock=False, reason_code="classifier_failure")
