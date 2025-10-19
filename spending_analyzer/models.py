"""Data models and structures.

Stage 1: Placeholder module.
Will define Transaction, CategoryRule, and Aggregates data classes.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class Transaction:
    """Represents a single bank transaction.
    
    Attributes:
        operation_date: Date when operation was initiated.
        completed_date: Date when operation was completed by bank (or status string).
        purpose: Payment purpose/description.
        expense_amount: Expense amount (None if this is income).
        income_amount: Income amount (None if this is expense).
        currency: Currency code (e.g., 'RUB').
        category: Assigned category name (set during categorization).
    """
    operation_date: datetime
    completed_date: str  # Date string or status like 'В обработке'
    purpose: str
    expense_amount: Optional[Decimal]
    income_amount: Optional[Decimal]
    currency: str
    category: str = "Other"
    
    # TODO: Add validation and helper methods in Stage 2


@dataclass
class CategoryRule:
    """Represents a single categorization rule.
    
    Attributes:
        mask: Pattern to match (substring, glob, or regex).
        category: Category name to assign.
        goal_per_day: Daily spending goal for this category.
        is_regex: True if mask should be treated as regex.
    """
    mask: str
    category: str
    goal_per_day: Decimal
    is_regex: bool = False
    
    # TODO: Add matching logic in Stage 5


# Additional aggregate data structures will be added in later stages

