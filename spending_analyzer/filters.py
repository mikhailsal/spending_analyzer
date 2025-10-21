"""Transaction filtering logic.

Stage 4: Implements filters by date, purpose (substring/regex), and currency.
Status filtering (include_pending) is handled in csv_reader.py during loading.
"""

from typing import List, Optional
from datetime import datetime, date
import re

from .models import Transaction


def filter_by_date(
    transactions: List[Transaction], 
    date_from: Optional[datetime] = None, 
    date_to: Optional[datetime] = None
) -> List[Transaction]:
    """Filter transactions by date range.
    
    Args:
        transactions: List of Transaction objects.
        date_from: Start date (inclusive), None for no lower bound.
        date_to: End date (inclusive), None for no upper bound.
        
    Returns:
        Filtered list of transactions.
    """
    if date_from is None and date_to is None:
        return transactions
    
    result = []
    for trans in transactions:
        if trans.operation_date is None:
            continue
        
        # Convert date_from/date_to to datetime if they are date objects (for comparison)
        if date_from is not None:
            if isinstance(date_from, date) and not isinstance(date_from, datetime):
                # Convert to datetime at start of day
                compare_from = datetime.combine(date_from, datetime.min.time())
            else:
                compare_from = date_from
            
            if trans.operation_date < compare_from:
                continue
        
        if date_to is not None:
            if isinstance(date_to, date) and not isinstance(date_to, datetime):
                # Convert to datetime at end of day
                compare_to = datetime.combine(date_to, datetime.max.time())
            else:
                compare_to = date_to
            
            if trans.operation_date > compare_to:
                continue
        
        result.append(trans)
    
    return result


def filter_by_purpose(
    transactions: List[Transaction], 
    include: Optional[str] = None, 
    exclude: Optional[str] = None
) -> List[Transaction]:
    """Filter transactions by purpose substring or regex.
    
    Args:
        transactions: List of Transaction objects.
        include: Pattern to include (supports 're:' prefix for regex).
        exclude: Pattern to exclude (supports 're:' prefix for regex).
        
    Returns:
        Filtered list of transactions.
    """
    if include is None and exclude is None:
        return transactions
    
    # Prepare include pattern
    include_pattern = None
    if include:
        if include.startswith("re:"):
            include_pattern = re.compile(include[3:], re.IGNORECASE)
        else:
            # Substring match (case-insensitive)
            include_pattern = re.compile(re.escape(include), re.IGNORECASE)
    
    # Prepare exclude pattern
    exclude_pattern = None
    if exclude:
        if exclude.startswith("re:"):
            exclude_pattern = re.compile(exclude[3:], re.IGNORECASE)
        else:
            # Substring match (case-insensitive)
            exclude_pattern = re.compile(re.escape(exclude), re.IGNORECASE)
    
    result = []
    for trans in transactions:
        purpose = trans.purpose or ""
        
        # Apply include filter
        if include_pattern:
            if not include_pattern.search(purpose):
                continue
        
        # Apply exclude filter
        if exclude_pattern:
            if exclude_pattern.search(purpose):
                continue
        
        result.append(trans)
    
    return result


def filter_by_currency(
    transactions: List[Transaction],
    currency: Optional[str] = None,
    amount_source: str = "operation"
) -> List[Transaction]:
    """Filter transactions by currency.
    
    Args:
        transactions: List of Transaction objects.
        currency: Currency code (e.g., 'RUB'). None means no filtering.
        amount_source: Which currency to check ('operation' or 'account').
        
    Returns:
        Filtered list of transactions.
    """
    if currency is None:
        return transactions
    
    currency_upper = currency.upper()
    result = []
    
    for trans in transactions:
        if amount_source == "operation":
            trans_currency = trans.operation_currency
        else:  # account
            trans_currency = trans.account_currency
        
        if trans_currency.upper() == currency_upper:
            result.append(trans)
    
    return result

