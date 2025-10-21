"""Tests for Stage 4: Filter functions."""

import os
import sys
from pathlib import Path
from datetime import datetime, date
from decimal import Decimal
import pytest

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.filters import (
    filter_by_date,
    filter_by_purpose,
    filter_by_currency,
)
from tools.spending_analyzer.spending_analyzer.models import Transaction


def make_transaction(
    operation_date: datetime,
    purpose: str = "Test purpose",
    expense: Decimal = Decimal("100.00"),
    currency: str = "RUB",
) -> Transaction:
    """Helper to create a transaction for testing."""
    return Transaction(
        operation_date=operation_date,
        completed_date="01.01.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=expense,
        operation_currency=currency,
        income_amount_account=None,
        expense_amount_account=expense,
        account_currency=currency,
        purpose=purpose,
        card_number="*0000",
    )


# ==============================
# Date Filtering Tests
# ==============================

def test_filter_by_date_no_filters_returns_all():
    """When no date filters are provided, all transactions should be returned."""
    trans1 = make_transaction(datetime(2025, 1, 1, 10, 0))
    trans2 = make_transaction(datetime(2025, 1, 15, 14, 30))
    trans3 = make_transaction(datetime(2025, 2, 1, 9, 0))
    transactions = [trans1, trans2, trans3]
    
    result = filter_by_date(transactions)
    assert len(result) == 3
    assert result == transactions


def test_filter_by_date_from_only():
    """Filter with only date_from should include transactions on or after that date."""
    trans1 = make_transaction(datetime(2025, 1, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 1, 15, 14, 30))
    trans3 = make_transaction(datetime(2025, 1, 20, 9, 0))
    transactions = [trans1, trans2, trans3]
    
    date_from = datetime(2025, 1, 15, 0, 0)
    result = filter_by_date(transactions, date_from=date_from)
    
    assert len(result) == 2
    assert trans2 in result
    assert trans3 in result
    assert trans1 not in result


def test_filter_by_date_to_only():
    """Filter with only date_to should include transactions on or before that date."""
    trans1 = make_transaction(datetime(2025, 1, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 1, 15, 14, 30))
    trans3 = make_transaction(datetime(2025, 1, 20, 9, 0))
    transactions = [trans1, trans2, trans3]
    
    date_to = datetime(2025, 1, 15, 23, 59)
    result = filter_by_date(transactions, date_to=date_to)
    
    assert len(result) == 2
    assert trans1 in result
    assert trans2 in result
    assert trans3 not in result


def test_filter_by_date_range():
    """Filter with both date_from and date_to should include transactions within range."""
    trans1 = make_transaction(datetime(2025, 1, 5, 10, 0))
    trans2 = make_transaction(datetime(2025, 1, 10, 14, 30))
    trans3 = make_transaction(datetime(2025, 1, 15, 9, 0))
    trans4 = make_transaction(datetime(2025, 1, 20, 12, 0))
    transactions = [trans1, trans2, trans3, trans4]
    
    date_from = datetime(2025, 1, 10, 0, 0)
    date_to = datetime(2025, 1, 15, 23, 59)
    result = filter_by_date(transactions, date_from=date_from, date_to=date_to)
    
    assert len(result) == 2
    assert trans2 in result
    assert trans3 in result


def test_filter_by_date_handles_date_objects():
    """Filter should work with date objects (not just datetime)."""
    trans1 = make_transaction(datetime(2025, 1, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 1, 15, 14, 30))
    trans3 = make_transaction(datetime(2025, 1, 20, 9, 0))
    transactions = [trans1, trans2, trans3]
    
    # Using date objects instead of datetime
    date_from = date(2025, 1, 15)
    date_to = date(2025, 1, 15)
    result = filter_by_date(transactions, date_from=date_from, date_to=date_to)
    
    # Should include trans2 (which is on 2025-01-15)
    assert len(result) == 1
    assert trans2 in result


def test_filter_by_date_excludes_none_dates():
    """Test that filter handles edge case of transaction list correctly."""
    # Note: Transaction model validates that operation_date cannot be None,
    # so this test just verifies that valid transactions are properly filtered
    trans1 = make_transaction(datetime(2025, 1, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 1, 5, 10, 0))
    transactions = [trans1, trans2]
    
    # Filter to only include transactions from Jan 8 onwards
    date_from = datetime(2025, 1, 8, 0, 0)
    result = filter_by_date(transactions, date_from=date_from)
    
    # Should only include trans1 (Jan 10), not trans2 (Jan 5)
    assert len(result) == 1
    assert trans1 in result
    assert trans2 not in result


def test_filter_by_date_empty_list():
    """Filtering an empty list should return empty list."""
    result = filter_by_date([], date_from=datetime(2025, 1, 1))
    assert result == []


# ==============================
# Purpose Filtering Tests
# ==============================

def test_filter_by_purpose_no_filters_returns_all():
    """When no purpose filters are provided, all transactions should be returned."""
    trans1 = make_transaction(datetime(2025, 1, 1), purpose="Вкусвилл")
    trans2 = make_transaction(datetime(2025, 1, 2), purpose="Магнит")
    trans3 = make_transaction(datetime(2025, 1, 3), purpose="Яндекс Go")
    transactions = [trans1, trans2, trans3]
    
    result = filter_by_purpose(transactions)
    assert len(result) == 3
    assert result == transactions


def test_filter_by_purpose_include_substring():
    """Include filter with substring should match case-insensitively."""
    trans1 = make_transaction(datetime(2025, 1, 1), purpose="Вкусвилл")
    trans2 = make_transaction(datetime(2025, 1, 2), purpose="Магнит")
    trans3 = make_transaction(datetime(2025, 1, 3), purpose="Яндекс Go")
    transactions = [trans1, trans2, trans3]
    
    # Case-insensitive substring match
    result = filter_by_purpose(transactions, include="вкусвилл")
    assert len(result) == 1
    assert trans1 in result


def test_filter_by_purpose_include_regex():
    """Include filter with 're:' prefix should use regex matching."""
    trans1 = make_transaction(datetime(2025, 1, 1), purpose="Вкусвилл")
    trans2 = make_transaction(datetime(2025, 1, 2), purpose="Магнит")
    trans3 = make_transaction(datetime(2025, 1, 3), purpose="Дикси")
    transactions = [trans1, trans2, trans3]
    
    # Regex to match Вкусвилл or Магнит
    result = filter_by_purpose(transactions, include="re:(Вкусвилл|Магнит)")
    assert len(result) == 2
    assert trans1 in result
    assert trans2 in result


def test_filter_by_purpose_exclude_substring():
    """Exclude filter with substring should remove matching transactions."""
    trans1 = make_transaction(datetime(2025, 1, 1), purpose="Вкусвилл")
    trans2 = make_transaction(datetime(2025, 1, 2), purpose="Магнит")
    trans3 = make_transaction(datetime(2025, 1, 3), purpose="Яндекс Go")
    transactions = [trans1, trans2, trans3]
    
    result = filter_by_purpose(transactions, exclude="Яндекс")
    assert len(result) == 2
    assert trans1 in result
    assert trans2 in result
    assert trans3 not in result


def test_filter_by_purpose_exclude_regex():
    """Exclude filter with 're:' prefix should use regex matching."""
    trans1 = make_transaction(datetime(2025, 1, 1), purpose="Вкусвилл")
    trans2 = make_transaction(datetime(2025, 1, 2), purpose="Магнит")
    trans3 = make_transaction(datetime(2025, 1, 3), purpose="Московский транспорт")
    transactions = [trans1, trans2, trans3]
    
    # Exclude anything with "транспорт"
    result = filter_by_purpose(transactions, exclude="re:транспорт")
    assert len(result) == 2
    assert trans3 not in result


def test_filter_by_purpose_include_and_exclude():
    """Both include and exclude filters should work together."""
    trans1 = make_transaction(datetime(2025, 1, 1), purpose="Вкусвилл продукты")
    trans2 = make_transaction(datetime(2025, 1, 2), purpose="Магнит продукты")
    trans3 = make_transaction(datetime(2025, 1, 3), purpose="Яндекс продукты")
    trans4 = make_transaction(datetime(2025, 1, 4), purpose="Яндекс Go")
    transactions = [trans1, trans2, trans3, trans4]
    
    # Include "продукты" but exclude "Яндекс"
    result = filter_by_purpose(transactions, include="продукты", exclude="Яндекс")
    assert len(result) == 2
    assert trans1 in result
    assert trans2 in result


def test_filter_by_purpose_handles_empty_purpose():
    """Transactions with empty purpose should be handled correctly."""
    trans1 = make_transaction(datetime(2025, 1, 1), purpose="Вкусвилл")
    trans2 = make_transaction(datetime(2025, 1, 2), purpose="")
    trans3 = make_transaction(datetime(2025, 1, 3), purpose="Магнит")
    transactions = [trans1, trans2, trans3]
    
    result = filter_by_purpose(transactions, include="Вкусвилл")
    assert len(result) == 1
    assert trans1 in result


def test_filter_by_purpose_case_insensitive():
    """Purpose filtering should be case-insensitive."""
    trans1 = make_transaction(datetime(2025, 1, 1), purpose="ВКУСВИЛЛ")
    trans2 = make_transaction(datetime(2025, 1, 2), purpose="вкусвилл")
    trans3 = make_transaction(datetime(2025, 1, 3), purpose="Вкусвилл")
    transactions = [trans1, trans2, trans3]
    
    result = filter_by_purpose(transactions, include="вКуСвИлЛ")
    assert len(result) == 3


# ==============================
# Currency Filtering Tests
# ==============================

def test_filter_by_currency_no_filter_returns_all():
    """When no currency filter is provided, all transactions should be returned."""
    trans1 = make_transaction(datetime(2025, 1, 1), currency="RUB")
    trans2 = make_transaction(datetime(2025, 1, 2), currency="USD")
    trans3 = make_transaction(datetime(2025, 1, 3), currency="EUR")
    transactions = [trans1, trans2, trans3]
    
    result = filter_by_currency(transactions)
    assert len(result) == 3
    assert result == transactions


def test_filter_by_currency_operation_source():
    """Filter by operation currency."""
    trans1 = make_transaction(datetime(2025, 1, 1), currency="RUB")
    trans2 = make_transaction(datetime(2025, 1, 2), currency="USD")
    trans3 = make_transaction(datetime(2025, 1, 3), currency="EUR")
    transactions = [trans1, trans2, trans3]
    
    result = filter_by_currency(transactions, currency="RUB", amount_source="operation")
    assert len(result) == 1
    assert trans1 in result


def test_filter_by_currency_case_insensitive():
    """Currency filtering should be case-insensitive."""
    trans1 = make_transaction(datetime(2025, 1, 1), currency="RUB")
    trans2 = make_transaction(datetime(2025, 1, 2), currency="usd")
    transactions = [trans1, trans2]
    
    result = filter_by_currency(transactions, currency="rub", amount_source="operation")
    assert len(result) == 1
    assert trans1 in result


def test_filter_by_currency_account_source():
    """Filter by account currency."""
    # Create transaction with different operation and account currencies
    trans1 = Transaction(
        operation_date=datetime(2025, 1, 1, 10, 0),
        completed_date="01.01.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=Decimal("100.00"),
        operation_currency="USD",
        income_amount_account=None,
        expense_amount_account=Decimal("90.00"),
        account_currency="RUB",
        purpose="Test",
        card_number="*0000",
    )
    trans2 = make_transaction(datetime(2025, 1, 2), currency="EUR")
    transactions = [trans1, trans2]
    
    result = filter_by_currency(transactions, currency="RUB", amount_source="account")
    assert len(result) == 1
    assert trans1 in result


def test_filter_by_currency_empty_list():
    """Filtering an empty list should return empty list."""
    result = filter_by_currency([], currency="RUB")
    assert result == []


# ==============================
# Integration Tests
# ==============================

def test_combined_filters():
    """Test combining multiple filters together."""
    trans1 = make_transaction(datetime(2025, 1, 10, 10, 0), purpose="Вкусвилл", currency="RUB")
    trans2 = make_transaction(datetime(2025, 1, 15, 14, 30), purpose="Магнит", currency="RUB")
    trans3 = make_transaction(datetime(2025, 1, 20, 9, 0), purpose="Яндекс Go", currency="USD")
    trans4 = make_transaction(datetime(2025, 1, 25, 12, 0), purpose="Вкусвилл", currency="RUB")
    transactions = [trans1, trans2, trans3, trans4]
    
    # Filter by date range, purpose include, and currency
    date_from = datetime(2025, 1, 10, 0, 0)
    date_to = datetime(2025, 1, 20, 23, 59)
    
    result = filter_by_date(transactions, date_from=date_from, date_to=date_to)
    result = filter_by_purpose(result, include="Вкусвилл")
    result = filter_by_currency(result, currency="RUB")
    
    assert len(result) == 1
    assert trans1 in result


def test_integration_with_sample_csv():
    """Integration test with actual sample CSV."""
    from tools.spending_analyzer.spending_analyzer.csv_reader import read_csv
    
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    transactions = read_csv(str(sample_path))
    original_count = len(transactions)
    assert original_count == 9  # From previous test
    
    # Filter by date range (Oct 10-16)
    date_from = datetime(2025, 10, 10, 0, 0)
    date_to = datetime(2025, 10, 16, 23, 59)
    filtered = filter_by_date(transactions, date_from=date_from, date_to=date_to)
    
    # Should include transactions on Oct 10, 15, 16
    assert len(filtered) > 0
    assert len(filtered) < original_count
    
    # All filtered transactions should be within range
    for trans in filtered:
        assert trans.operation_date >= date_from
        assert trans.operation_date <= date_to


def test_integration_purpose_filter_with_sample():
    """Test purpose filtering with sample CSV."""
    from tools.spending_analyzer.spending_analyzer.csv_reader import read_csv
    
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    transactions = read_csv(str(sample_path))
    
    # Filter for "Вкусвилл" transactions
    filtered = filter_by_purpose(transactions, include="Вкусвилл")
    
    # Should have at least one Вкусвилл transaction
    assert len(filtered) >= 1
    
    # All should contain "Вкусвилл" in purpose
    for trans in filtered:
        assert "вкусвилл" in trans.purpose.lower()


def test_integration_exclude_refunds():
    """Test excluding refunds by purpose."""
    from tools.spending_analyzer.spending_analyzer.csv_reader import read_csv
    
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    transactions = read_csv(str(sample_path))
    original_count = len(transactions)
    
    # Exclude transactions with "Возврат" in purpose
    filtered = filter_by_purpose(transactions, exclude="Возврат")
    
    # Should filter out 2 refund transactions
    assert len(filtered) == original_count - 2
    
    # None should contain "Возврат"
    for trans in filtered:
        assert "возврат" not in trans.purpose.lower()

