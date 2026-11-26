"""Server-side validation for grade forms (US09, US10)."""
from decimal import Decimal, InvalidOperation

from .models import NOTE_MAX, NOTE_MIN

COMMENT_MAX_LENGTH = 1000


def parse_grade(raw: str | None) -> tuple[Decimal | None, str | None]:
    """Return (value, error). Accepts '14', '14.5' or '14,5'; range 0-20, max 2 decimals."""
    text = (raw or "").strip().replace(",", ".")
    if not text:
        return None, "The grade is required."
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None, "The grade must be a number (e.g. 14 or 14.5)."
    if not value.is_finite():
        return None, "The grade must be a number (e.g. 14 or 14.5)."
    if value < NOTE_MIN or value > NOTE_MAX:
        return None, "The grade must be between 0 and 20."
    if value.as_tuple().exponent < -2:
        return None, "The grade can have at most 2 decimal places."
    return value.quantize(Decimal("0.01")), None


def parse_comment(raw: str | None) -> tuple[str | None, str | None]:
    text = (raw or "").strip()
    if len(text) > COMMENT_MAX_LENGTH:
        return None, f"The comment must not exceed {COMMENT_MAX_LENGTH} characters."
    return (text or None), None


def parse_int(raw: str | None) -> int | None:
    try:
        return int(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
