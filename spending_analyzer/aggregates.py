"""Aggregation and metrics calculation.

Stage 6: Implements grouping by category/date, average calculations, and goal comparisons.
Stage 7: Implements "days without spending" calculation.
"""

from typing import List, Dict, Optional, Literal, Union
from decimal import Decimal, ROUND_CEILING
from datetime import datetime, date
from collections import defaultdict
import math
import logging

from .models import Transaction, CategoryRule

logger = logging.getLogger(__name__)


# Configuration for unreachable goal output
class UnreachableGoalFormat:
    """Configuration options for formatting unreachable goals."""
    INF = 'inf'  # Return float('inf')
    DASH = 'dash'  # Return '—' string
    TEXT = 'text'  # Return descriptive text
    
    VALID_FORMATS = {INF, DASH, TEXT}


def calculate_period_days(
    transactions: List[Transaction],
    date_from: Optional[date] = None,
    date_to: Optional[date] = None
) -> int:
    """Calculate the number of calendar days in the analysis period.
    
    Args:
        transactions: List of transactions with operation dates.
        date_from: Explicit start date for analysis period (optional).
        date_to: Explicit end date for analysis period (optional).
        
    Returns:
        Number of calendar days in the period (inclusive).
        If date_from/date_to are provided, uses those (even if no transactions on those dates).
        Otherwise, calculates from min/max transaction dates.
        Returns 1 minimum (for safety in averages).
        
    Raises:
        ValueError: If date_from > date_to.
    """
    # If explicit date range is provided, use it
    if date_from is not None and date_to is not None:
        if date_from > date_to:
            raise ValueError(f"Invalid date range: date_from ({date_from}) must not be after date_to ({date_to})")
        delta = (date_to - date_from).days + 1
        return max(1, delta)
    
    # If only one explicit date provided, calculate from transactions
    if date_from is not None or date_to is not None:
        if not transactions:
            return 1
        
        # Extract dates (day only, ignore time)
        dates = []
        for txn in transactions:
            if txn.operation_date is not None:
                dates.append(txn.operation_date.date())
        
        if not dates:
            return 1
        
        # Use explicit date if provided, otherwise use min/max from transactions
        min_date = date_from if date_from is not None else min(dates)
        max_date = date_to if date_to is not None else max(dates)
        
        delta = (max_date - min_date).days + 1
        return max(1, delta)
    
    # Fallback: calculate from transaction dates
    if not transactions:
        return 1
    
    # Extract dates (day only, ignore time)
    dates = []
    for txn in transactions:
        if txn.operation_date is not None:
            dates.append(txn.operation_date.date())
    
    if not dates:
        return 1
    
    min_date = min(dates)
    max_date = max(dates)
    
    # Calculate days between (inclusive)
    delta = (max_date - min_date).days + 1
    
    # Ensure at least 1 day for average calculations
    return max(1, delta)


def get_expense_amount(
    transaction: Transaction,
    amount_source: Literal['operation', 'account', 'auto'] = 'auto'
) -> Decimal:
    """Extract expense amount from transaction based on source preference.
    
    Args:
        transaction: Transaction object.
        amount_source: Which amount to use ('operation', 'account', or 'auto').
        
    Returns:
        Expense amount as Decimal (0 if no expense).
        Negative amounts (refunds) are returned as-is (negative).
    """
    if amount_source == 'operation':
        return transaction.expense_amount_operation or Decimal(0)
    elif amount_source == 'account':
        return transaction.expense_amount_account or Decimal(0)
    else:  # 'auto' - prefer operation, fallback to account
        return transaction.expense_amount_operation or transaction.expense_amount_account or Decimal(0)


def aggregate_by_category(
    transactions: List[Transaction],
    rules: List[CategoryRule],
    period_days: Optional[int] = None,
    *,
    amount_source: Literal['operation', 'account', 'auto'] = 'auto',
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    unreachable_format: str = UnreachableGoalFormat.INF
) -> Dict[str, dict]:
    """Group transactions by category and calculate metrics.
    
    Handles negative amounts (refunds) by subtracting them from category totals.
    
    Args:
        transactions: List of categorized Transaction objects.
        rules: List of CategoryRule objects (to get goals per day).
        period_days: Number of days in analysis period (for average calculation).
                     If None, will be calculated from transaction dates or date_from/date_to.
        amount_source: Which amount column to use.
        date_from: Explicit start date for analysis period (optional).
        date_to: Explicit end date for analysis period (optional).
        unreachable_format: How to format unreachable goals ('inf', 'dash', or 'text').
        
    Returns:
        Dictionary mapping category names to metrics:
        - 'sum': Total expenses (Decimal)
        - 'count': Number of transactions (int)
        - 'average_per_day': Average daily expense (Decimal)
        - 'goal_per_day': Daily spending goal for category (Decimal or None)
        - 'delta_to_goal': Difference between average and goal (Decimal or None)
        - 'days_without_spending': Days needed to return to goal (int, float, str, or None)
        
    Warnings:
        Logs a warning if transactions contain multiple currencies, as summing
        different currencies without conversion may produce incorrect results.
    """
    if period_days is None:
        period_days = calculate_period_days(transactions, date_from, date_to)
    
    # Check for multi-currency transactions and warn
    currencies = set()
    for txn in transactions:
        if amount_source in ('operation', 'auto'):
            currencies.add(txn.operation_currency)
        if amount_source == 'account':
            currencies.add(txn.account_currency)
    
    if len(currencies) > 1:
        logger.warning(
            f"Multi-currency transactions detected: {sorted(currencies)}. "
            f"Summing different currencies without conversion may produce incorrect results. "
            f"Consider filtering by currency or using a single currency."
        )
    
    # Build goal lookup by category
    goal_by_category = {rule.category: rule.goal_per_day for rule in rules}
    
    # Aggregate by category
    aggregates = defaultdict(lambda: {'sum': Decimal(0), 'count': 0})
    
    for txn in transactions:
        category = txn.category
        expense = get_expense_amount(txn, amount_source)
        
        # Handle negative amounts (refunds) - they reduce the total
        aggregates[category]['sum'] += expense
        aggregates[category]['count'] += 1
    
    # Calculate derived metrics
    result = {}
    for category, data in aggregates.items():
        total_sum = data['sum']
        count = data['count']
        
        # Average per day
        average_per_day = total_sum / Decimal(period_days)
        
        # Goal and delta
        goal_per_day = goal_by_category.get(category)
        if goal_per_day is not None:
            delta_to_goal = average_per_day - goal_per_day
            
            # Calculate days without spending
            try:
                days_without_spending = calculate_days_without_spending(
                    total_spent=total_sum,
                    goal_per_day=goal_per_day,
                    period_days=period_days,
                    unreachable_format=unreachable_format
                )
            except ValueError as e:
                # Log error for invalid goals but continue processing
                logger.error(f"Error calculating days without spending for category '{category}': {e}")
                days_without_spending = None
        else:
            delta_to_goal = None
            days_without_spending = None
        
        result[category] = {
            'sum': total_sum,
            'count': count,
            'average_per_day': average_per_day,
            'goal_per_day': goal_per_day,
            'delta_to_goal': delta_to_goal,
            'days_without_spending': days_without_spending,
        }
    
    return result


def aggregate_by_date(
    transactions: List[Transaction],
    *,
    amount_source: Literal['operation', 'account', 'auto'] = 'auto'
) -> Dict[str, Dict[str, Union[Decimal, int]]]:
    """Group transactions by date and sum expenses.
    
    Handles negative amounts (refunds) by subtracting them from daily totals.
    
    Args:
        transactions: List of Transaction objects with parsed dates.
        amount_source: Which amount column to use.
        
    Returns:
        Dictionary mapping date strings (YYYY-MM-DD) to {'sum': Decimal, 'count': int}.
        
    Warnings:
        Logs a warning if transactions contain multiple currencies, as summing
        different currencies without conversion may produce incorrect results.
    """
    # Check for multi-currency transactions and warn
    currencies = set()
    for txn in transactions:
        if amount_source in ('operation', 'auto'):
            currencies.add(txn.operation_currency)
        if amount_source == 'account':
            currencies.add(txn.account_currency)
    
    if len(currencies) > 1:
        logger.warning(
            f"Multi-currency transactions detected: {sorted(currencies)}. "
            f"Summing different currencies without conversion may produce incorrect results. "
            f"Consider filtering by currency or using a single currency."
        )
    
    daily_data = defaultdict(lambda: {'sum': Decimal(0), 'count': 0})
    
    for txn in transactions:
        if txn.operation_date is None:
            continue
        
        date_key = txn.operation_date.date().isoformat()  # YYYY-MM-DD
        
        expense = get_expense_amount(txn, amount_source)
        daily_data[date_key]['sum'] += expense
        daily_data[date_key]['count'] += 1
    
    # Convert defaultdict to regular dict and sort by date
    return dict(sorted(daily_data.items()))


def calculate_days_without_spending(
    total_spent: Decimal,
    goal_per_day: Decimal,
    period_days: int,
    unreachable_format: str = UnreachableGoalFormat.INF
) -> Union[int, float, str]:
    """Calculate the number of "zero spending" days needed to return to the goal.
    
    Formula: N = max(0, ceil(S/G - D))
    Where:
    - S = total_spent (total expenses for the category)
    - G = goal_per_day (daily spending goal)
    - D = period_days (number of calendar days in the analyzed period)
    
    The logic is: we want (S) / (D + N) <= G, which means N >= S/G - D
    
    Args:
        total_spent: Total amount spent in the category during the period.
        goal_per_day: Daily spending goal for the category.
        period_days: Number of calendar days in the analysis period.
        unreachable_format: How to format unreachable goals ('inf', 'dash', or 'text').
        
    Returns:
        Number of zero-spending days needed (int), or unreachable indicator based on format:
        - 'inf': returns float('inf')
        - 'dash': returns '—' string
        - 'text': returns 'unreachable' string
        
    Raises:
        ValueError: If goal_per_day is negative or unreachable_format is invalid.
        
    Special cases:
        - If goal_per_day < 0: raises ValueError (invalid goal)
        - If goal_per_day = 0 and total_spent > 0: returns unreachable indicator
        - If goal_per_day = 0 and total_spent <= 0: returns 0 (already at/below goal)
        - If total_spent <= 0 (all refunds): returns 0 (already below goal)
        - If already at or below goal: returns 0
        
    Examples:
        >>> calculate_days_without_spending(Decimal("1000"), Decimal("100"), 5)
        5  # Need 5 zero days: 1000/(5+5)=100 per day
        
        >>> calculate_days_without_spending(Decimal("400"), Decimal("100"), 5)
        0  # 400/5=80/day, already below goal
        
        >>> calculate_days_without_spending(Decimal("100"), Decimal("0"), 5)
        inf  # Goal is zero, can't reach without complete abstention
        
        >>> calculate_days_without_spending(Decimal("100"), Decimal("0"), 5, 'dash')
        '—'  # Goal is zero, formatted as dash
    """
    # Validate unreachable_format
    if unreachable_format not in UnreachableGoalFormat.VALID_FORMATS:
        raise ValueError(
            f"Invalid unreachable_format '{unreachable_format}'. "
            f"Must be one of: {', '.join(UnreachableGoalFormat.VALID_FORMATS)}"
        )
    
    # Validate goal_per_day
    if goal_per_day < Decimal("0"):
        raise ValueError(
            f"Invalid goal_per_day: {goal_per_day}. Daily goal cannot be negative."
        )
    
    # Edge case: goal is zero
    if goal_per_day == Decimal("0"):
        if total_spent > Decimal("0"):
            # Spent money with zero goal = unreachable without complete abstention
            logger.warning(
                f"Goal is zero but spent {total_spent}. "
                f"Cannot reach goal without complete abstention from spending."
            )
            return _format_unreachable(unreachable_format)
        else:
            # No spending or refunds with zero goal = already at/below goal
            return 0
    
    # Edge case: negative or zero spending (refunds exceed expenses)
    if total_spent <= Decimal("0"):
        return 0  # Already below goal
    
    # Calculate current average spending per day
    current_avg = total_spent / Decimal(period_days)
    
    # If already at or below goal, no zero days needed
    if current_avg <= goal_per_day:
        return 0
    
    # Calculate N using the formula: N >= S/G - D
    # We need: S / (D + N) <= G
    # Rearranging: S <= G * (D + N)
    # S <= G*D + G*N
    # S - G*D <= G*N
    # (S - G*D) / G <= N
    # S/G - D <= N
    
    # Using Decimal division and ceiling
    ratio = total_spent / goal_per_day  # S/G
    days_needed = ratio - Decimal(period_days)  # S/G - D
    
    # Ceiling operation using Decimal.quantize
    if days_needed <= Decimal("0"):
        return 0
    
    # Round up to get integer number of days
    # Use Decimal's quantize with ROUND_CEILING for proper ceiling
    days_needed_ceil = days_needed.quantize(Decimal("1"), rounding=ROUND_CEILING)
    
    return int(days_needed_ceil)


def _format_unreachable(format_type: str) -> Union[float, str]:
    """Format unreachable goal indicator based on format type.
    
    Args:
        format_type: One of 'inf', 'dash', or 'text'.
        
    Returns:
        Formatted unreachable indicator.
    """
    if format_type == UnreachableGoalFormat.INF:
        return float('inf')
    elif format_type == UnreachableGoalFormat.DASH:
        return '—'
    elif format_type == UnreachableGoalFormat.TEXT:
        return 'unreachable'
    else:
        return float('inf')  # Fallback

