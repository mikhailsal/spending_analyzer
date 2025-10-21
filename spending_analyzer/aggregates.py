"""Aggregation and metrics calculation.

Stage 6: Implements grouping by category/date, average calculations, and goal comparisons.
"""

from typing import List, Dict, Optional, Literal
from decimal import Decimal
from datetime import datetime, date
from collections import defaultdict
import math
import logging

from .models import Transaction, CategoryRule

logger = logging.getLogger(__name__)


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
    date_to: Optional[date] = None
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
        
    Returns:
        Dictionary mapping category names to metrics:
        - 'sum': Total expenses (Decimal)
        - 'count': Number of transactions (int)
        - 'average_per_day': Average daily expense (Decimal)
        - 'goal_per_day': Daily spending goal for category (Decimal or None)
        - 'delta_to_goal': Difference between average and goal (Decimal or None)
        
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
        else:
            delta_to_goal = None
        
        result[category] = {
            'sum': total_sum,
            'count': count,
            'average_per_day': average_per_day,
            'goal_per_day': goal_per_day,
            'delta_to_goal': delta_to_goal,
        }
    
    return result


def aggregate_by_date(
    transactions: List[Transaction],
    *,
    amount_source: Literal['operation', 'account', 'auto'] = 'auto'
) -> Dict[str, Decimal]:
    """Group transactions by date and sum expenses.
    
    Handles negative amounts (refunds) by subtracting them from daily totals.
    
    Args:
        transactions: List of Transaction objects with parsed dates.
        amount_source: Which amount column to use.
        
    Returns:
        Dictionary mapping date strings (YYYY-MM-DD) to total expenses.
        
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
    
    daily_totals = defaultdict(lambda: Decimal(0))
    
    for txn in transactions:
        if txn.operation_date is None:
            continue
        
        # Extract date (day only, ignore time)
        date_key = txn.operation_date.date().isoformat()  # YYYY-MM-DD
        
        expense = get_expense_amount(txn, amount_source)
        daily_totals[date_key] += expense
    
    # Convert defaultdict to regular dict and sort by date
    return dict(sorted(daily_totals.items()))

