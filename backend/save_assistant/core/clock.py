from datetime import UTC, datetime


def utcnow() -> datetime:
    """Real-world timestamp (provenance). In-game dates are stored separately."""
    return datetime.now(UTC).replace(tzinfo=None)
