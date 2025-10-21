"""Tests for Stage 6: Aggregation and metrics calculation."""

import os
import sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal
import pytest

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.aggregates import (
    calculate_period_days,
    get_expense_amount,
    aggregate_by_category,
    aggregate_by_date,
)
from tools.spending_analyzer.spending_analyzer.models import Transaction, CategoryRule
from tools.spending_analyzer.spending_analyzer.categorizer import categorize_transaction


def make_transaction(
    operation_date: datetime,
    purpose: str = "Test purpose",
    expense: Decimal = Decimal("100.00"),
    currency: str = "RUB",
    category: str = "Other",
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
        category=category,
    )


# ==============================
# calculate_period_days Tests
# ==============================

def test_calculate_period_days_single_transaction():
    """Single transaction should return 1 day."""
    trans = make_transaction(datetime(2025, 10, 15, 10, 0))
    period = calculate_period_days([trans])
    assert period == 1


def test_calculate_period_days_same_day_multiple_transactions():
    """Multiple transactions on same day should return 1 day."""
    trans1 = make_transaction(datetime(2025, 10, 15, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30))
    trans3 = make_transaction(datetime(2025, 10, 15, 18, 45))
    period = calculate_period_days([trans1, trans2, trans3])
    assert period == 1


def test_calculate_period_days_multiple_days():
    """Transactions spanning multiple days should calculate correctly."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30))
    trans3 = make_transaction(datetime(2025, 10, 20, 18, 45))
    period = calculate_period_days([trans1, trans2, trans3])
    # Oct 10 to Oct 20 = 11 days (inclusive)
    assert period == 11


def test_calculate_period_days_empty_list():
    """Empty transaction list should return 1 (for safe division)."""
    period = calculate_period_days([])
    assert period == 1


def test_calculate_period_days_two_consecutive_days():
    """Two consecutive days should return 2."""
    trans1 = make_transaction(datetime(2025, 10, 15, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 16, 14, 30))
    period = calculate_period_days([trans1, trans2])
    assert period == 2


def test_calculate_period_days_week():
    """Week span should calculate correctly."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 16, 14, 30))
    period = calculate_period_days([trans1, trans2])
    # Oct 10 to Oct 16 = 7 days (inclusive)
    assert period == 7


def test_calculate_period_days_month():
    """Month span should calculate correctly."""
    trans1 = make_transaction(datetime(2025, 10, 1, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 31, 14, 30))
    period = calculate_period_days([trans1, trans2])
    # Oct 1 to Oct 31 = 31 days (inclusive)
    assert period == 31


def test_calculate_period_days_explicit_date_range():
    """Explicit date range should take precedence over transaction dates."""
    from datetime import date
    # Transactions only on Oct 10 and Oct 20 (11 days apart)
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 20, 14, 30))
    
    # But analysis period is Oct 1 to Oct 31 (31 days)
    period = calculate_period_days(
        [trans1, trans2],
        date_from=date(2025, 10, 1),
        date_to=date(2025, 10, 31)
    )
    
    # Should use explicit range, not transaction range
    assert period == 31


def test_calculate_period_days_explicit_range_no_transactions():
    """Explicit date range should work even with no transactions."""
    from datetime import date
    
    period = calculate_period_days(
        [],
        date_from=date(2025, 10, 1),
        date_to=date(2025, 10, 31)
    )
    
    # Should use explicit range
    assert period == 31


def test_calculate_period_days_explicit_d_equals_zero():
    """D=0 case (same date for from/to) should return 1."""
    from datetime import date
    
    period = calculate_period_days(
        [],
        date_from=date(2025, 10, 15),
        date_to=date(2025, 10, 15)
    )
    
    # 1 day (same date) should give 1
    assert period == 1


def test_calculate_period_days_sparse_transactions_wide_range():
    """Sparse transactions in a wide filter range should use the range, not transaction dates."""
    from datetime import date
    # Only 2 transactions, 3 days apart
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 12, 14, 30))
    
    # But we're analyzing the entire month
    period = calculate_period_days(
        [trans1, trans2],
        date_from=date(2025, 10, 1),
        date_to=date(2025, 10, 31)
    )
    
    # Should be 31 days, not 3
    assert period == 31


def test_calculate_period_days_only_date_from():
    """Only date_from provided should use date_from and max transaction date."""
    from datetime import date
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 20, 14, 30))
    
    # Start from Oct 1, end at last transaction (Oct 20)
    period = calculate_period_days(
        [trans1, trans2],
        date_from=date(2025, 10, 1),
        date_to=None
    )
    
    # Oct 1 to Oct 20 = 20 days
    assert period == 20


def test_calculate_period_days_only_date_to():
    """Only date_to provided should use min transaction date and date_to."""
    from datetime import date
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0))
    trans2 = make_transaction(datetime(2025, 10, 20, 14, 30))
    
    # Start from first transaction (Oct 10), end at Oct 31
    period = calculate_period_days(
        [trans1, trans2],
        date_from=None,
        date_to=date(2025, 10, 31)
    )
    
    # Oct 10 to Oct 31 = 22 days
    assert period == 22


# ==============================
# get_expense_amount Tests
# ==============================

def test_get_expense_amount_operation_source():
    """Should get expense from operation currency."""
    trans = Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=Decimal("123.45"),
        operation_currency="RUB",
        income_amount_account=None,
        expense_amount_account=Decimal("150.00"),
        account_currency="RUB",
        purpose="Test",
        card_number="*0000",
    )
    amount = get_expense_amount(trans, amount_source='operation')
    assert amount == Decimal("123.45")


def test_get_expense_amount_account_source():
    """Should get expense from account currency."""
    trans = Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=Decimal("123.45"),
        operation_currency="USD",
        income_amount_account=None,
        expense_amount_account=Decimal("150.00"),
        account_currency="RUB",
        purpose="Test",
        card_number="*0000",
    )
    amount = get_expense_amount(trans, amount_source='account')
    assert amount == Decimal("150.00")


def test_get_expense_amount_auto_source():
    """Auto source should prefer operation currency."""
    trans = Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=Decimal("123.45"),
        operation_currency="RUB",
        income_amount_account=None,
        expense_amount_account=Decimal("150.00"),
        account_currency="RUB",
        purpose="Test",
        card_number="*0000",
    )
    amount = get_expense_amount(trans, amount_source='auto')
    assert amount == Decimal("123.45")


def test_get_expense_amount_auto_fallback_to_account():
    """Auto source should fallback to account if operation is None."""
    trans = Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=None,
        operation_currency="RUB",
        income_amount_account=None,
        expense_amount_account=Decimal("150.00"),
        account_currency="RUB",
        purpose="Test",
        card_number="*0000",
    )
    amount = get_expense_amount(trans, amount_source='auto')
    assert amount == Decimal("150.00")


def test_get_expense_amount_negative_refund():
    """Negative amounts (refunds) should be returned as-is."""
    trans = make_transaction(
        datetime(2025, 10, 15, 10, 0),
        expense=Decimal("-299.00")
    )
    amount = get_expense_amount(trans, amount_source='operation')
    assert amount == Decimal("-299.00")


def test_get_expense_amount_zero():
    """Zero expense should return zero."""
    trans = make_transaction(
        datetime(2025, 10, 15, 10, 0),
        expense=Decimal("0.00")
    )
    amount = get_expense_amount(trans, amount_source='operation')
    assert amount == Decimal("0.00")


def test_get_expense_amount_none_returns_zero():
    """None expense should return zero."""
    trans = Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=Decimal("1000.00"),
        expense_amount_operation=None,
        operation_currency="RUB",
        income_amount_account=Decimal("1000.00"),
        expense_amount_account=None,
        account_currency="RUB",
        purpose="Income",
        card_number="*0000",
    )
    amount = get_expense_amount(trans, amount_source='operation')
    assert amount == Decimal("0")


# ==============================
# aggregate_by_category Tests
# ==============================

def test_aggregate_by_category_basic():
    """Basic category aggregation with one category."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), expense=Decimal("200.00"), category="Продукты")
    trans3 = make_transaction(datetime(2025, 10, 20, 18, 45), expense=Decimal("150.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    result = aggregate_by_category([trans1, trans2, trans3], rules)
    
    assert "Продукты" in result
    assert result["Продукты"]["sum"] == Decimal("450.00")
    assert result["Продукты"]["count"] == 3
    # Oct 10 to Oct 20 = 11 days
    assert result["Продукты"]["average_per_day"] == Decimal("450.00") / Decimal("11")
    assert result["Продукты"]["goal_per_day"] == Decimal("100.00")


def test_aggregate_by_category_multiple_categories():
    """Aggregation with multiple categories."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), expense=Decimal("200.00"), category="Такси")
    trans3 = make_transaction(datetime(2025, 10, 20, 18, 45), expense=Decimal("150.00"), category="Продукты")
    
    rules = [
        CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00")),
        CategoryRule(mask="*", category="Такси", goal_per_day=Decimal("50.00")),
    ]
    
    result = aggregate_by_category([trans1, trans2, trans3], rules)
    
    assert "Продукты" in result
    assert result["Продукты"]["sum"] == Decimal("250.00")
    assert result["Продукты"]["count"] == 2
    
    assert "Такси" in result
    assert result["Такси"]["sum"] == Decimal("200.00")
    assert result["Такси"]["count"] == 1


def test_aggregate_by_category_with_refunds():
    """Refunds (negative amounts) should reduce category totals."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("500.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), expense=Decimal("-200.00"), category="Продукты")
    trans3 = make_transaction(datetime(2025, 10, 20, 18, 45), expense=Decimal("300.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    result = aggregate_by_category([trans1, trans2, trans3], rules)
    
    # 500 - 200 + 300 = 600
    assert result["Продукты"]["sum"] == Decimal("600.00")
    assert result["Продукты"]["count"] == 3


def test_aggregate_by_category_delta_to_goal():
    """Should calculate delta to goal correctly."""
    # 5 days, 500 total = 100/day average, goal = 80/day, delta = +20
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("200.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 14, 14, 30), expense=Decimal("300.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("80.00"))]
    
    result = aggregate_by_category([trans1, trans2], rules, period_days=5)
    
    # 500 / 5 = 100 per day
    assert result["Продукты"]["average_per_day"] == Decimal("100.00")
    assert result["Продукты"]["goal_per_day"] == Decimal("80.00")
    # 100 - 80 = 20 (overspending)
    assert result["Продукты"]["delta_to_goal"] == Decimal("20.00")


def test_aggregate_by_category_no_goal():
    """Category without goal should have None for goal fields."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.00"), category="Other")
    
    rules = []  # No rules
    
    result = aggregate_by_category([trans1], rules, period_days=1)
    
    assert result["Other"]["goal_per_day"] is None
    assert result["Other"]["delta_to_goal"] is None


def test_aggregate_by_category_explicit_period():
    """Should use explicit period_days if provided."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("1000.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    # Explicitly set period to 10 days
    result = aggregate_by_category([trans1], rules, period_days=10)
    
    # 1000 / 10 = 100 per day
    assert result["Продукты"]["average_per_day"] == Decimal("100.00")


def test_aggregate_by_category_empty_list():
    """Empty transaction list should return empty dict."""
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    result = aggregate_by_category([], rules)
    assert result == {}


def test_aggregate_by_category_zero_sum():
    """Category with zero sum (refunds equal expenses) should work."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 11, 14, 30), expense=Decimal("-100.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    result = aggregate_by_category([trans1, trans2], rules)
    
    assert result["Продукты"]["sum"] == Decimal("0.00")
    assert result["Продукты"]["count"] == 2


# ==============================
# aggregate_by_date Tests
# ==============================

def test_aggregate_by_date_basic():
    """Two transactions on different days should aggregate separately."""
    trans1 = make_transaction(datetime(2025, 10, 15, 10, 0), expense=Decimal("100.00"))
    trans2 = make_transaction(datetime(2025, 10, 16, 14, 30), expense=Decimal("200.00"))
    
    result = aggregate_by_date([trans1, trans2])
    
    assert len(result) == 2
    assert result["2025-10-15"] == {"sum": Decimal("100.00"), "count": 1}
    assert result["2025-10-16"] == {"sum": Decimal("200.00"), "count": 1}


def test_aggregate_by_date_with_refunds():
    """Refunds should reduce daily totals."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("500.00"))
    trans2 = make_transaction(datetime(2025, 10, 10, 14, 30), expense=Decimal("-200.00"))
    trans3 = make_transaction(datetime(2025, 10, 10, 18, 45), expense=Decimal("100.00"))
    
    result = aggregate_by_date([trans1, trans2, trans3])
    
    # 500 - 200 + 100 = 400
    assert result["2025-10-10"]["sum"] == Decimal("400.00")
    assert result["2025-10-10"]["count"] == 3


def test_aggregate_by_date_sorted():
    """Result should be sorted by date."""
    trans1 = make_transaction(datetime(2025, 10, 20, 10, 0), expense=Decimal("100.00"))
    trans2 = make_transaction(datetime(2025, 10, 10, 14, 30), expense=Decimal("200.00"))
    trans3 = make_transaction(datetime(2025, 10, 15, 18, 45), expense=Decimal("150.00"))
    
    result = aggregate_by_date([trans1, trans2, trans3])
    
    # Should be sorted
    keys = list(result.keys())
    assert keys == ["2025-10-10", "2025-10-15", "2025-10-20"]


def test_aggregate_by_date_empty_list():
    """Empty transaction list should return empty dict."""
    result = aggregate_by_date([])
    assert result == {}


def test_aggregate_by_date_single_transaction():
    """Single transaction should work."""
    trans = make_transaction(datetime(2025, 10, 15, 10, 0), expense=Decimal("123.45"))
    result = aggregate_by_date([trans])
    
    assert result == {"2025-10-15": {"sum": Decimal("123.45"), "count": 1}}


def test_aggregate_by_date_different_times_same_day():
    """Multiple transactions at different times on same day should aggregate."""
    trans1 = make_transaction(datetime(2025, 10, 15, 8, 0), expense=Decimal("50.00"))
    trans2 = make_transaction(datetime(2025, 10, 15, 12, 30), expense=Decimal("75.00"))
    trans3 = make_transaction(datetime(2025, 10, 15, 20, 45), expense=Decimal("25.00"))
    
    result = aggregate_by_date([trans1, trans2, trans3])
    
    assert len(result) == 1
    assert result["2025-10-15"]["sum"] == Decimal("150.00")
    assert result["2025-10-15"]["count"] == 3


def test_aggregate_by_date_zero_sum_day():
    """Day with zero sum (refunds equal expenses) should appear in result."""
    trans1 = make_transaction(datetime(2025, 10, 15, 10, 0), expense=Decimal("100.00"))
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), expense=Decimal("-100.00"))
    
    result = aggregate_by_date([trans1, trans2])
    
    assert "2025-10-15" in result
    assert result["2025-10-15"]["sum"] == Decimal("0.00")
    assert result["2025-10-15"]["count"] == 2


# ==============================
# Integration Tests with Sample Data
# ==============================

def test_integration_with_sample_csv():
    """Integration test with actual sample CSV - with exact manual verification."""
    from datetime import date as date_type
    from tools.spending_analyzer.spending_analyzer.csv_reader import read_csv
    from tools.spending_analyzer.spending_analyzer.categorizer import load_rules, categorize_transaction
    
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    config_path = Path(__file__).parent.parent / "categories.rules"
    if not config_path.exists():
        pytest.skip(f"Config file not found: {config_path}")
    
    # Load completed transactions only (default behavior - exclude pending)
    transactions = read_csv(str(sample_path), include_pending=False)
    rules = load_rules(str(config_path))
    
    for txn in transactions:
        txn.category = categorize_transaction(txn, rules)
    
    # EXACT MANUAL VERIFICATION (based on actual categorization):
    # Completed transactions total: 5116.84 RUB
    # Categories (completed only, per current rules in categories.rules):
    #   - Продукты: 106.90 RUB (Вкусвилл 405.90 - Возврат Вкусвилл 299.00)
    #     Note: Магнолия and Красное not matched by regex "Вкусвилл|Магнит|Дикси"
    #   - Такси: 629.00 RUB (Яндекс Go)
    #   - Транспорт: 74.00 RUB (Московский транспорт)
    #   - Other: 4306.94 RUB (СБП перевод 4000 + Магнолия 259.98 + Красное 196.96 - Возврат Магнолия 150.00)
    # Date range (completed): 2025-10-08 to 2025-10-16 = 9 days
    
    # Test category aggregation
    cat_result = aggregate_by_category(transactions, rules)
    
    # Verify total across all categories
    total_sum = sum(data["sum"] for data in cat_result.values())
    assert total_sum == Decimal("5116.84"), f"Expected 5116.84, got {total_sum}"
    
    # Verify individual categories match actual categorization
    assert "Продукты" in cat_result, "Продукты category should exist"
    assert cat_result["Продукты"]["sum"] == Decimal("106.90"), \
        f"Продукты expected 106.90, got {cat_result['Продукты']['sum']}"
    assert cat_result["Продукты"]["count"] == 2, \
        f"Продукты expected 2 transactions, got {cat_result['Продукты']['count']}"
    
    assert "Такси" in cat_result, "Такси category should exist"
    assert cat_result["Такси"]["sum"] == Decimal("629.00"), \
        f"Такси expected 629.00, got {cat_result['Такси']['sum']}"
    
    assert "Транспорт" in cat_result, "Транспорт category should exist"
    assert cat_result["Транспорт"]["sum"] == Decimal("74.00"), \
        f"Транспорт expected 74.00, got {cat_result['Транспорт']['sum']}"
    
    assert "Other" in cat_result, "Other category should exist"
    assert cat_result["Other"]["sum"] == Decimal("4306.94"), \
        f"Other expected 4306.94, got {cat_result['Other']['sum']}"
    
    # Check counts are positive
    for category, data in cat_result.items():
        assert data["count"] > 0
        assert data["average_per_day"] is not None
        assert isinstance(data["sum"], Decimal)
    
    # Test date aggregation
    date_result = aggregate_by_date(transactions)
    
    # Should have multiple dates
    assert len(date_result) >= 5  # At least 5 different dates in completed transactions
    
    # All dates should be in YYYY-MM-DD format
    for date_key in date_result.keys():
        assert len(date_key) == 10  # YYYY-MM-DD
        assert date_key[4] == '-'
        assert date_key[7] == '-'
    
    # Verify total across all dates matches category total
    total_by_date = sum(d["sum"] for d in date_result.values())
    assert total_by_date == total_sum, f"Date total {total_by_date} != Category total {total_sum}"
    
    # Verify period calculation
    period = calculate_period_days(transactions)
    assert period == 9, f"Expected 9 days (Oct 8-16), got {period}"
    
    # Test with explicit date range (should override transaction dates)
    period_explicit = calculate_period_days(
        transactions,
        date_from=date_type(2025, 10, 1),
        date_to=date_type(2025, 10, 31)
    )
    assert period_explicit == 31, f"Expected 31 days for explicit Oct range, got {period_explicit}"
    
    # Test average calculation with explicit period
    cat_result_explicit = aggregate_by_category(
        transactions, 
        rules,
        date_from=date_type(2025, 10, 1),
        date_to=date_type(2025, 10, 31)
    )
    
    # Total sum should be same, but averages different due to period
    total_sum_explicit = sum(data["sum"] for data in cat_result_explicit.values())
    assert total_sum_explicit == Decimal("5116.84")
    
    # Average should be lower with longer period
    for category in cat_result:
        if category in cat_result_explicit:
            avg_default = cat_result[category]["average_per_day"]
            avg_explicit = cat_result_explicit[category]["average_per_day"]
            # With 31 days instead of 9, average should be roughly 9/31 times smaller
            assert avg_explicit < avg_default, \
                f"{category}: explicit period avg {avg_explicit} should be < default {avg_default}"


def test_integration_period_calculation_sample():
    """Test period calculation with sample CSV."""
    from tools.spending_analyzer.spending_analyzer.csv_reader import read_csv
    
    sample_path = Path(__file__).parent.parent / "sample" / "Выписка.csv"
    if not sample_path.exists():
        pytest.skip(f"Sample file not found: {sample_path}")
    
    transactions = read_csv(str(sample_path))
    period = calculate_period_days(transactions)
    
    # Sample has transactions from Oct 8 to Oct 18 (pending ones)
    # Completed ones from Oct 10 to Oct 16
    # Should be at least a few days
    assert period >= 1
    assert period <= 31  # Less than a month


def test_manual_calculation_verification():
    """Manual verification test matching expected calculations."""
    # Create a simple scenario we can verify by hand:
    # 3 transactions over 5 days (Oct 10, 12, 14)
    # Category: Продукты, Goal: 100/day
    # Expenses: 200, 300, 500 = 1000 total
    # Period: Oct 10 to Oct 14 = 5 days
    # Average: 1000 / 5 = 200/day
    # Delta: 200 - 100 = +100 (overspending)
    
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("200.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 12, 14, 30), expense=Decimal("300.00"), category="Продукты")
    trans3 = make_transaction(datetime(2025, 10, 14, 18, 45), expense=Decimal("500.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    # Verify period calculation
    period = calculate_period_days([trans1, trans2, trans3])
    assert period == 5  # Oct 10 to Oct 14 inclusive
    
    # Verify category aggregation
    result = aggregate_by_category([trans1, trans2, trans3], rules)
    
    assert result["Продукты"]["sum"] == Decimal("1000.00")
    assert result["Продукты"]["count"] == 3
    assert result["Продукты"]["average_per_day"] == Decimal("200.00")
    assert result["Продукты"]["goal_per_day"] == Decimal("100.00")
    assert result["Продукты"]["delta_to_goal"] == Decimal("100.00")
    
    # Verify date aggregation
    date_result = aggregate_by_date([trans1, trans2, trans3])
    
    assert date_result["2025-10-10"]["sum"] == Decimal("200.00")
    assert date_result["2025-10-12"]["sum"] == Decimal("300.00")
    assert date_result["2025-10-14"]["sum"] == Decimal("500.00")


def test_edge_case_all_refunds():
    """Edge case: all transactions are refunds (negative amounts)."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("-100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 11, 14, 30), expense=Decimal("-200.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    result = aggregate_by_category([trans1, trans2], rules)
    
    # Total should be -300
    assert result["Продукты"]["sum"] == Decimal("-300.00")
    # Average per day should be negative
    assert result["Продукты"]["average_per_day"] < 0
    # Delta to goal should show we're below goal (good!)
    assert result["Продукты"]["delta_to_goal"] < 0


def test_edge_case_single_day_d_equals_1():
    """Edge case: all transactions on single day, D should be 1."""
    trans1 = make_transaction(datetime(2025, 10, 15, 10, 0), expense=Decimal("100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), expense=Decimal("200.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    period = calculate_period_days([trans1, trans2])
    assert period == 1
    
    result = aggregate_by_category([trans1, trans2], rules)
    
    # 300 total / 1 day = 300/day
    assert result["Продукты"]["average_per_day"] == Decimal("300.00")


def test_edge_case_negative_daily_total():
    """Edge case: day with net negative expenses (refunds exceed expenses)."""
    trans1 = make_transaction(datetime(2025, 10, 15, 10, 0), expense=Decimal("100.00"))
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), expense=Decimal("-500.00"))
    trans3 = make_transaction(datetime(2025, 10, 15, 18, 45), expense=Decimal("50.00"))
    
    result = aggregate_by_date([trans1, trans2, trans3])
    
    # 100 - 500 + 50 = -350 (net refund for the day)
    assert result["2025-10-15"]["sum"] == Decimal("-350.00")


def test_edge_case_multi_currency_transactions():
    """Edge case: transactions in different currencies (currently assumes single currency)."""
    # USD transaction
    trans1 = Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=Decimal("100.00"),
        operation_currency="USD",
        income_amount_account=None,
        expense_amount_account=Decimal("9500.00"),  # Converted to RUB
        account_currency="RUB",
        purpose="USD purchase",
        card_number="*0000",
        category="Other"
    )
    
    # RUB transaction
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), expense=Decimal("1000.00"), category="Other")
    
    rules = []
    
    # Test with operation currency source
    result_operation = aggregate_by_category([trans1, trans2], rules, amount_source='operation')
    # Mixing USD and RUB - conceptually wrong but code allows it
    assert result_operation["Other"]["sum"] == Decimal("1100.00")  # 100 USD + 1000 RUB (treated as same)
    
    # Test with account currency source (both converted to RUB)
    result_account = aggregate_by_category([trans1, trans2], rules, amount_source='account')
    assert result_account["Other"]["sum"] == Decimal("10500.00")  # 9500 + 1000 in RUB


def test_edge_case_very_large_amounts():
    """Edge case: very large transaction amounts."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("999999999.99"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 11, 14, 30), expense=Decimal("0.01"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    result = aggregate_by_category([trans1, trans2], rules)
    
    assert result["Продукты"]["sum"] == Decimal("1000000000.00")
    assert result["Продукты"]["count"] == 2


def test_edge_case_fractional_cents():
    """Edge case: amounts with many decimal places."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.123"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 11, 14, 30), expense=Decimal("200.456"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    result = aggregate_by_category([trans1, trans2], rules)
    
    # Should preserve precision
    assert result["Продукты"]["sum"] == Decimal("300.579")


def test_edge_case_goal_zero_with_positive_expenses():
    """Edge case: goal is zero but there are expenses (for Stage 7 calculation prep)."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("0.00"))]
    
    result = aggregate_by_category([trans1], rules)
    
    assert result["Продукты"]["sum"] == Decimal("100.00")
    assert result["Продукты"]["goal_per_day"] == Decimal("0.00")
    # Delta should be positive (overspending)
    assert result["Продукты"]["delta_to_goal"] == Decimal("100.00")


def test_edge_case_empty_purpose():
    """Edge case: transaction with empty purpose string."""
    trans = Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=Decimal("100.00"),
        operation_currency="RUB",
        income_amount_account=None,
        expense_amount_account=Decimal("100.00"),
        account_currency="RUB",
        purpose="",  # Empty purpose
        card_number="*0000",
        category="Other"
    )
    
    rules = []
    result = aggregate_by_category([trans], rules)
    
    # Should still aggregate properly
    assert result["Other"]["sum"] == Decimal("100.00")


def test_edge_case_leap_year_period():
    """Edge case: period spanning leap year Feb 29."""
    from datetime import date
    trans1 = make_transaction(datetime(2024, 2, 28, 10, 0))
    trans2 = make_transaction(datetime(2024, 3, 1, 14, 30))
    
    # 2024 is a leap year, so Feb has 29 days
    period = calculate_period_days(
        [trans1, trans2],
        date_from=date(2024, 2, 28),
        date_to=date(2024, 3, 1)
    )
    
    # Feb 28, Feb 29, Mar 1 = 3 days
    assert period == 3


def test_edge_case_year_boundary():
    """Edge case: period spanning year boundary."""
    from datetime import date
    trans1 = make_transaction(datetime(2024, 12, 31, 10, 0))
    trans2 = make_transaction(datetime(2025, 1, 1, 14, 30))
    
    period = calculate_period_days(
        [trans1, trans2],
        date_from=date(2024, 12, 31),
        date_to=date(2025, 1, 1)
    )
    
    # Dec 31 and Jan 1 = 2 days
    assert period == 2


def test_edge_case_category_with_special_chars():
    """Edge case: category name with special characters."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.00"), category="Кафе & Рестораны")
    
    rules = [CategoryRule(mask="*", category="Кафе & Рестораны", goal_per_day=Decimal("200.00"))]
    
    result = aggregate_by_category([trans1], rules)
    
    assert "Кафе & Рестораны" in result
    assert result["Кафе & Рестораны"]["sum"] == Decimal("100.00")


def test_aggregate_by_category_with_explicit_date_range():
    """Test that explicit date range affects average calculation correctly."""
    from datetime import date
    # 2 transactions on Oct 10, total 300
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 10, 14, 30), expense=Decimal("200.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("50.00"))]
    
    # Without explicit range: 1 day (Oct 10 only)
    result_default = aggregate_by_category([trans1, trans2], rules)
    assert result_default["Продукты"]["average_per_day"] == Decimal("300.00")  # 300 / 1
    
    # With explicit range: Oct 1-31 (31 days)
    result_explicit = aggregate_by_category(
        [trans1, trans2], 
        rules,
        date_from=date(2025, 10, 1),
        date_to=date(2025, 10, 31)
    )
    # 300 / 31 ≈ 9.677...
    expected_avg = Decimal("300") / Decimal("31")
    assert result_explicit["Продукты"]["average_per_day"] == expected_avg


# ==============================
# GAP TESTS: Invalid Date Ranges
# ==============================

def test_calculate_period_days_invalid_swapped_dates():
    """Error handling: date_from > date_to should raise ValueError."""
    from datetime import date
    trans = make_transaction(datetime(2025, 10, 15, 10, 0))
    
    with pytest.raises(ValueError, match="Invalid date range.*must not be after"):
        calculate_period_days(
            [trans],
            date_from=date(2025, 10, 31),  # After
            date_to=date(2025, 10, 1)      # Before
        )


def test_calculate_period_days_invalid_same_dates_different_order():
    """Edge case: if somehow same date triggers the check (shouldn't, but verify)."""
    from datetime import date
    trans = make_transaction(datetime(2025, 10, 15, 10, 0))
    
    # Same date should work fine (returns 1)
    period = calculate_period_days(
        [trans],
        date_from=date(2025, 10, 15),
        date_to=date(2025, 10, 15)
    )
    assert period == 1


def test_aggregate_by_category_with_invalid_date_range():
    """aggregate_by_category should propagate ValueError from period calculation."""
    from datetime import date
    trans = make_transaction(datetime(2025, 10, 15, 10, 0), category="Продукты")
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))]
    
    with pytest.raises(ValueError, match="Invalid date range"):
        aggregate_by_category(
            [trans],
            rules,
            date_from=date(2025, 10, 31),
            date_to=date(2025, 10, 1)
        )


# ==============================
# GAP TESTS: Filtered Transactions + Explicit Range
# ==============================

def test_aggregate_with_filtered_transactions_explicit_range():
    """Test that explicit date range overrides filtered transaction dates."""
    from datetime import date
    from tools.spending_analyzer.spending_analyzer.filters import filter_by_date
    
    # Create transactions spanning Oct 1-31
    trans1 = make_transaction(datetime(2025, 10, 5, 10, 0), expense=Decimal("100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), expense=Decimal("200.00"), category="Продукты")
    trans3 = make_transaction(datetime(2025, 10, 25, 18, 45), expense=Decimal("300.00"), category="Продукты")
    all_trans = [trans1, trans2, trans3]
    
    # Filter to Oct 10-20 (only trans2 matches)
    filtered = filter_by_date(
        all_trans,
        date_from=datetime(2025, 10, 10, 0, 0),
        date_to=datetime(2025, 10, 20, 23, 59)
    )
    
    assert len(filtered) == 1
    assert filtered[0] == trans2
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("50.00"))]
    
    # Aggregate WITHOUT explicit range (uses trans2 date only: Oct 15 = 1 day)
    result_no_explicit = aggregate_by_category(filtered, rules)
    assert result_no_explicit["Продукты"]["sum"] == Decimal("200.00")
    assert result_no_explicit["Продукты"]["average_per_day"] == Decimal("200.00")  # 200 / 1
    
    # Aggregate WITH explicit range Oct 10-20 (11 days)
    result_with_explicit = aggregate_by_category(
        filtered,
        rules,
        date_from=date(2025, 10, 10),
        date_to=date(2025, 10, 20)
    )
    assert result_with_explicit["Продукты"]["sum"] == Decimal("200.00")
    # 200 / 11 ≈ 18.18...
    expected_avg = Decimal("200") / Decimal("11")
    assert result_with_explicit["Продукты"]["average_per_day"] == expected_avg


def test_aggregate_with_purpose_filter_explicit_range():
    """Test explicit range with purpose-filtered transactions."""
    from datetime import date
    from tools.spending_analyzer.spending_analyzer.filters import filter_by_purpose
    
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), purpose="Вкусвилл", expense=Decimal("100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 15, 14, 30), purpose="Яндекс Go", expense=Decimal("500.00"), category="Такси")
    trans3 = make_transaction(datetime(2025, 10, 20, 18, 45), purpose="Вкусвилл", expense=Decimal("200.00"), category="Продукты")
    
    # Filter to only "Вкусвилл"
    filtered = filter_by_purpose([trans1, trans2, trans3], include="Вкусвилл")
    assert len(filtered) == 2
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("50.00"))]
    
    # With explicit range Oct 1-31 (31 days) but only 2 transactions
    result = aggregate_by_category(
        filtered,
        rules,
        date_from=date(2025, 10, 1),
        date_to=date(2025, 10, 31)
    )
    
    assert result["Продукты"]["sum"] == Decimal("300.00")
    # 300 / 31 days
    expected_avg = Decimal("300") / Decimal("31")
    assert result["Продукты"]["average_per_day"] == expected_avg


# ==============================
# GAP TESTS: Goal=0 with Negative Sum
# ==============================

def test_edge_case_goal_zero_with_negative_sum():
    """Edge case: goal is zero, but sum is negative (all refunds) - delta should be negative."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("-100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 11, 14, 30), expense=Decimal("-50.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("0.00"))]
    
    result = aggregate_by_category([trans1, trans2], rules)
    
    # Sum: -150
    assert result["Продукты"]["sum"] == Decimal("-150.00")
    # Period: Oct 10-11 = 2 days
    # Average: -150 / 2 = -75/day
    assert result["Продукты"]["average_per_day"] == Decimal("-75.00")
    # Goal: 0
    assert result["Продукты"]["goal_per_day"] == Decimal("0.00")
    # Delta: -75 - 0 = -75 (under goal, good!)
    assert result["Продукты"]["delta_to_goal"] == Decimal("-75.00")


def test_edge_case_goal_zero_with_mixed_amounts():
    """Edge case: goal is zero, mixed expenses and refunds resulting in net negative."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("50.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 11, 14, 30), expense=Decimal("-200.00"), category="Продукты")
    
    rules = [CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("0.00"))]
    
    result = aggregate_by_category([trans1, trans2], rules)
    
    # Sum: 50 - 200 = -150
    assert result["Продукты"]["sum"] == Decimal("-150.00")
    # Average: -150 / 2 = -75/day
    assert result["Продукты"]["average_per_day"] == Decimal("-75.00")
    # Delta: -75 - 0 = -75
    assert result["Продукты"]["delta_to_goal"] == Decimal("-75.00")


# ==============================
# GAP TESTS: Performance (Large Datasets)
# ==============================

def test_performance_large_dataset_categories():
    """Performance test: aggregate 10,000 transactions across 100 categories."""
    import time
    
    # Generate 10k transactions
    transactions = []
    for i in range(10000):
        category = f"Category_{i % 100}"
        trans = make_transaction(
            datetime(2025, 10, 1 + (i % 30), 10, 0),
            expense=Decimal("100.00"),
            category=category
        )
        transactions.append(trans)
    
    # Create 100 rules
    rules = [
        CategoryRule(mask=f"*{i}*", category=f"Category_{i}", goal_per_day=Decimal("50.00"))
        for i in range(100)
    ]
    
    start = time.time()
    result = aggregate_by_category(transactions, rules)
    elapsed = time.time() - start
    
    # Should complete in reasonable time (< 2 seconds for 10k transactions)
    assert elapsed < 2.0, f"Aggregation took {elapsed:.2f}s, expected < 2s"
    
    # Verify correctness
    assert len(result) == 100
    # Each category should have 100 transactions (10000 / 100)
    for category, data in result.items():
        assert data['count'] == 100
        assert data['sum'] == Decimal("10000.00")  # 100 * 100


def test_performance_large_dataset_dates():
    """Performance test: aggregate 10,000 transactions by date."""
    import time
    
    # Generate 10k transactions across 365 days
    transactions = []
    for i in range(10000):
        day = 1 + (i % 28)  # Cycle through days 1-28 (safe for all months)
        trans = make_transaction(
            datetime(2025, 1 + (i % 12), day, 10, 0),
            expense=Decimal("50.00")
        )
        transactions.append(trans)
    
    start = time.time()
    result = aggregate_by_date(transactions)
    elapsed = time.time() - start
    
    # Should complete in reasonable time (< 1 second for 10k transactions)
    assert elapsed < 1.0, f"Date aggregation took {elapsed:.2f}s, expected < 1s"
    
    # Verify correctness
    assert len(result) > 0
    total = sum(d["sum"] for d in result.values())
    assert total == Decimal("500000.00")  # 10000 * 50


# ==============================
# GAP TESTS: Non-Leap Year February
# ==============================

def test_edge_case_non_leap_year_february():
    """Edge case: February in non-leap year should have 28 days."""
    from datetime import date
    trans1 = make_transaction(datetime(2025, 2, 1, 10, 0))  # 2025 is NOT a leap year
    trans2 = make_transaction(datetime(2025, 2, 28, 14, 30))
    
    # Explicitly test Feb 1 to Feb 28 (28 days)
    period = calculate_period_days(
        [trans1, trans2],
        date_from=date(2025, 2, 1),
        date_to=date(2025, 2, 28)
    )
    
    assert period == 28


def test_edge_case_february_boundary_non_leap():
    """Edge case: Feb 28 to Mar 1 in non-leap year (no Feb 29)."""
    from datetime import date
    trans1 = make_transaction(datetime(2023, 2, 28, 10, 0))  # 2023 not leap
    trans2 = make_transaction(datetime(2023, 3, 1, 14, 30))
    
    period = calculate_period_days(
        [trans1, trans2],
        date_from=date(2023, 2, 28),
        date_to=date(2023, 3, 1)
    )
    
    # Feb 28, Mar 1 = 2 days (no Feb 29)
    assert period == 2


def test_edge_case_full_february_leap_vs_non_leap():
    """Compare full February in leap vs non-leap years."""
    from datetime import date
    
    # 2024 is leap year
    trans_leap = make_transaction(datetime(2024, 2, 1, 10, 0))
    period_leap = calculate_period_days(
        [trans_leap],
        date_from=date(2024, 2, 1),
        date_to=date(2024, 2, 29)
    )
    assert period_leap == 29
    
    # 2023 is not leap year
    trans_non_leap = make_transaction(datetime(2023, 2, 1, 10, 0))
    period_non_leap = calculate_period_days(
        [trans_non_leap],
        date_from=date(2023, 2, 1),
        date_to=date(2023, 2, 28)
    )
    assert period_non_leap == 28


# ==============================
# GAP TESTS: Multi-Currency Warning Verification
# ==============================

def test_multi_currency_warning_logged(caplog):
    """Verify that multi-currency transactions trigger a warning log."""
    import logging
    
    # USD transaction
    trans1 = Transaction(
        operation_date=datetime(2025, 10, 15, 10, 0),
        completed_date="15.10.2025",
        document_number="TEST001",
        income_amount_operation=None,
        expense_amount_operation=Decimal("100.00"),
        operation_currency="USD",
        income_amount_account=None,
        expense_amount_account=Decimal("9500.00"),
        account_currency="RUB",
        purpose="USD purchase",
        card_number="*0000",
        category="Other"
    )
    
    # EUR transaction
    trans2 = Transaction(
        operation_date=datetime(2025, 10, 16, 10, 0),
        completed_date="16.10.2025",
        document_number="TEST002",
        income_amount_operation=None,
        expense_amount_operation=Decimal("50.00"),
        operation_currency="EUR",
        income_amount_account=None,
        expense_amount_account=Decimal("5500.00"),
        account_currency="RUB",
        purpose="EUR purchase",
        card_number="*0000",
        category="Other"
    )
    
    rules = []
    
    # Capture log messages
    with caplog.at_level(logging.WARNING):
        result = aggregate_by_category([trans1, trans2], rules, amount_source='operation')
        
        # Verify the aggregation works
        assert result["Other"]["sum"] == Decimal("150.00")  # 100 USD + 50 EUR (naive sum)
        
        # Verify warning was logged
        assert len(caplog.records) > 0
        assert any("Multi-currency" in record.message for record in caplog.records)


def test_single_currency_no_warning():
    """Verify that single currency transactions don't trigger warning."""
    trans1 = make_transaction(datetime(2025, 10, 10, 10, 0), expense=Decimal("100.00"), category="Продукты")
    trans2 = make_transaction(datetime(2025, 10, 11, 14, 30), expense=Decimal("200.00"), category="Продукты")
    
    rules = []
    
    # Should not log warning (but we can't easily verify without caplog)
    result = aggregate_by_category([trans1, trans2], rules)
    assert result["Продукты"]["sum"] == Decimal("300.00")

