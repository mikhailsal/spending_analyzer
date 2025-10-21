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
        document_number: Document/transaction ID (may be empty for some operations).
        income_amount_operation: Income amount in operation currency (None if expense).
        expense_amount_operation: Expense amount in operation currency (None if income).
        operation_currency: Currency code for operation amounts (e.g., 'RUB').
        income_amount_account: Income amount in account currency (None if expense).
        expense_amount_account: Expense amount in account currency (None if income).
        account_currency: Currency code for account amounts (e.g., 'RUB').
        purpose: Payment purpose/description.
        card_number: Card number used (e.g., '*0000', may be empty).
        category: Assigned category name (set during categorization).
    """
    operation_date: datetime
    completed_date: str  # Date string or status like 'В обработке <sup>2</sup>'
    document_number: str
    income_amount_operation: Optional[Decimal]
    expense_amount_operation: Optional[Decimal]
    operation_currency: str
    income_amount_account: Optional[Decimal]
    expense_amount_account: Optional[Decimal]
    account_currency: str
    purpose: str
    card_number: str
    category: str = "Other"
    
    def __post_init__(self):
        if self.operation_date is None:
            raise ValueError("operation_date is required")
        if not self.operation_currency:
            raise ValueError("operation_currency is required")
        # Additional validations can be added as needed
    
    @classmethod
    def from_dict(cls, row: dict[str, str]) -> 'Transaction':
        # Basic parsing - full parsing in parsers.py (Stage 3), but stubs here for integration
        op_date_str = row.get("Дата операции", "")
        try:
            op_date = datetime.strptime(op_date_str, "%d.%m.%Y %H:%M") if op_date_str else None
        except ValueError:
            op_date = None
        
        def parse_decimal(s: str) -> Optional[Decimal]:
            if not s:
                return None
            cleaned = s.replace(" ", "").replace(",", ".").strip()
            try:
                return Decimal(cleaned)
            except:
                return None
        
        return cls(
            operation_date=op_date,
            completed_date=row.get("Выполнено банком", ""),
            document_number=row.get("Номер документа", ""),
            income_amount_operation=parse_decimal(row.get("Сумма в валюте операции (поступления)", "")),
            expense_amount_operation=parse_decimal(row.get("Сумма в валюте операции (расходы)", "")),
            operation_currency=row.get("Валюта операции", ""),
            income_amount_account=parse_decimal(row.get("Сумма в валюте счета (поступления)", "")),
            expense_amount_account=parse_decimal(row.get("Сумма в валюте счета (расходы)", "")),
            account_currency=row.get("Валюта счета", ""),
            purpose=row.get("Детали операции (назначение платежа)", ""),
            card_number=row.get("Номер карты", ""),
        )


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

