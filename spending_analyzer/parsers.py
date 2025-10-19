"""Date and amount parsing utilities.

Stage 1: Placeholder module.
Will implement parsing for dates (dd.mm.yyyy hh:mm) and amounts (1 234,56).
"""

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
    # TODO: Implement in Stage 3
    raise NotImplementedError("Date parsing will be implemented in Stage 3")


def parse_amount(amount_str: str) -> Decimal:
    """Parse amount string in format '1 234,56'.
    
    Args:
        amount_str: Amount string with spaces and comma separator.
        
    Returns:
        Parsed Decimal value.
        
    Raises:
        ValueError: If amount format is invalid.
    """
    # TODO: Implement in Stage 3
    raise NotImplementedError("Amount parsing will be implemented in Stage 3")

