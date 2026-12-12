"""Domain errors. The API layer maps them to HTTP responses."""


class SaveAssistantError(Exception):
    """Base error with a stable machine-readable code."""

    code = "error"
    status = 400

    def __init__(self, message: str, *, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFound(SaveAssistantError):
    code = "not_found"
    status = 404


class ValidationFailed(SaveAssistantError):
    code = "validation_failed"
    status = 422


class Conflict(SaveAssistantError):
    code = "conflict"
    status = 409


class UnsupportedFile(SaveAssistantError):
    code = "unsupported_file"
    status = 415


class AssistantUnavailable(SaveAssistantError):
    code = "assistant_unavailable"
    status = 503
