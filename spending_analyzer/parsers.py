"""Date and amount parsing utilities.

Implements parsing for dates (dd.mm.yyyy hh:mm) and amounts (1 234,56).
"""

from __future__ import annotations

from decimal import Decimal
from datetime import datetime


def parse_date(date_str: str) -> datetime:
    """Parse date string in format 'dd.mm.yyyy hh:mm'.

    Args:
        date_str: Date string from CSV.

    Returns:
        Parsed datetime object (naive, local timezone).

    Raises:
        ValueError: If date format is invalid.
    """
    if date_str is None:
        raise ValueError("date_str is None")
    s = date_str.strip()
    if not s:
        raise ValueError("empty date string")
    # Strict format used by bank for operation datetime
    # Note: Does not handle seconds or other variations; assumes exact 'dd.mm.yyyy hh:mm'
    return datetime.strptime(s, "%d.%m.%Y %H:%M")


def parse_amount(amount_str: str) -> Decimal:
    """Parse amount string in format '1 234,56' (supports negatives).

    Args:
        amount_str: Amount string with spaces as thousand separators and comma as decimal separator.

    Returns:
        Parsed Decimal value.

    Raises:
        ValueError: If amount format is invalid or empty.
    """
    if amount_str is None:
        raise ValueError("amount_str is None")
    s = amount_str.strip()
    if s == "":
        raise ValueError("empty amount string")
    # Remove thousands separators and normalize decimal comma to dot
    normalized = s.replace(" ", "").replace(",", ".")
    # Let Decimal validate numeric content (including leading +/- and minus)
    return Decimal(normalized)

