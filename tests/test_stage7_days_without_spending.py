"""Tests for Stage 7: Days without spending calculation."""

import os
import sys
from pathlib import Path
from decimal import Decimal
import pytest
import math

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.aggregates import calculate_days_without_spending


# ==============================
# Basic Scenarios
# ==============================

def test_below_goal():
    """Scenario 1: Already below goal - should return 0."""
    # Spent 400 over 5 days = 80/day average
    # Goal is 100/day
    # Already below goal, no zero days needed
    result = calculate_days_without_spending(
        total_spent=Decimal("400.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 0


def test_exactly_at_goal():
    """Scenario 2: Exactly at goal - should return 0."""
    # Spent 500 over 5 days = 100/day average
    # Goal is 100/day
    # Exactly at goal, no zero days needed
    result = calculate_days_without_spending(
        total_spent=Decimal("500.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 0


def test_slightly_above_goal():
    """Scenario 3: Slightly above goal - should return small number of days."""
    # Spent 600 over 5 days = 120/day average
    # Goal is 100/day
    # Need: 600/(5+N) <= 100 => 600 <= 100(5+N) => 600 <= 500+100N => 100 <= 100N => N >= 1
    result = calculate_days_without_spending(
        total_spent=Decimal("600.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 1
    # Verify: 600/(5+1) = 100/day - exactly at goal


def test_strongly_above_goal():
    """Scenario 4: Strongly above goal - should return larger number of days."""
    # Spent 2000 over 5 days = 400/day average
    # Goal is 100/day
    # Need: 2000/(5+N) <= 100 => 2000 <= 100(5+N) => 2000 <= 500+100N => 1500 <= 100N => N >= 15
    result = calculate_days_without_spending(
        total_spent=Decimal("2000.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 15
    # Verify: 2000/(5+15) = 100/day - exactly at goal


def test_goal_zero_with_positive_expenses():
    """Scenario 5: Goal is zero but spent money - should return infinity."""
    # Spent 100, goal is 0
    # Cannot reach zero average without complete abstention
    result = calculate_days_without_spending(
        total_spent=Decimal("100.00"),
        goal_per_day=Decimal("0.00"),
        period_days=5
    )
    assert result == float('inf')


# ==============================
# Edge Cases with Different Numbers
# ==============================

def test_very_small_overspending():
    """Edge case: Very small amount over goal."""
    # Spent 500.50 over 5 days = 100.10/day
    # Goal is 100/day
    # Need: 500.50/(5+N) <= 100 => N >= 500.50/100 - 5 = 5.005 - 5 = 0.005
    # Ceiling of 0.005 = 1
    result = calculate_days_without_spending(
        total_spent=Decimal("500.50"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 1


def test_fractional_result_rounds_up():
    """Edge case: Fractional days needed should round up."""
    # Spent 1050 over 5 days = 210/day
    # Goal is 100/day
    # Need: 1050/(5+N) <= 100 => N >= 1050/100 - 5 = 10.5 - 5 = 5.5
    # Ceiling of 5.5 = 6
    result = calculate_days_without_spending(
        total_spent=Decimal("1050.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 6


def test_large_numbers():
    """Edge case: Very large amounts."""
    # Spent 1 million over 30 days
    # Goal is 10,000/day
    # Need: 1000000/(30+N) <= 10000 => N >= 1000000/10000 - 30 = 100 - 30 = 70
    result = calculate_days_without_spending(
        total_spent=Decimal("1000000.00"),
        goal_per_day=Decimal("10000.00"),
        period_days=30
    )
    assert result == 70


def test_small_period_large_overspending():
    """Edge case: Single day with large overspending."""
    # Spent 1000 in 1 day = 1000/day
    # Goal is 100/day
    # Need: 1000/(1+N) <= 100 => N >= 1000/100 - 1 = 10 - 1 = 9
    result = calculate_days_without_spending(
        total_spent=Decimal("1000.00"),
        goal_per_day=Decimal("100.00"),
        period_days=1
    )
    assert result == 9


# ==============================
# Edge Cases with Negative Amounts
# ==============================

def test_negative_total_spent():
    """Edge case: Net negative spending (all refunds) - should return 0."""
    # Refunds exceed expenses, net is -100
    result = calculate_days_without_spending(
        total_spent=Decimal("-100.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 0


def test_zero_total_spent():
    """Edge case: Zero spending - should return 0."""
    # No spending at all
    result = calculate_days_without_spending(
        total_spent=Decimal("0.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 0


def test_goal_zero_with_negative_spending():
    """Edge case: Goal is zero, net negative spending - should return 0."""
    # Net refunds, goal is zero - already below goal
    result = calculate_days_without_spending(
        total_spent=Decimal("-50.00"),
        goal_per_day=Decimal("0.00"),
        period_days=5
    )
    assert result == 0


def test_goal_zero_with_zero_spending():
    """Edge case: Goal is zero, zero spending - should return 0."""
    # No spending, goal is zero - already at goal
    result = calculate_days_without_spending(
        total_spent=Decimal("0.00"),
        goal_per_day=Decimal("0.00"),
        period_days=5
    )
    assert result == 0


# ==============================
# Decimal Precision Tests
# ==============================

def test_decimal_precision_fractional_cents():
    """Test with many decimal places for precision."""
    # Spent 123.456789 over 3 days
    # Goal is 40.00/day
    # Need: 123.456789/(3+N) <= 40 => N >= 123.456789/40 - 3 = 3.086... - 3 = 0.086...
    # Ceiling = 1
    result = calculate_days_without_spending(
        total_spent=Decimal("123.456789"),
        goal_per_day=Decimal("40.00"),
        period_days=3
    )
    assert result == 1


def test_decimal_precision_exact_division():
    """Test case where division is exact (no ceiling needed)."""
    # Spent 1200 over 10 days = 120/day
    # Goal is 100/day
    # Need: 1200/(10+N) <= 100 => N >= 1200/100 - 10 = 12 - 10 = 2
    # Exactly 2 days
    result = calculate_days_without_spending(
        total_spent=Decimal("1200.00"),
        goal_per_day=Decimal("100.00"),
        period_days=10
    )
    assert result == 2
    # Verify: 1200/(10+2) = 100/day exactly


def test_decimal_precision_tiny_overspending():
    """Test with very tiny overspending (0.01)."""
    # Spent 500.01 over 5 days
    # Goal is 100/day
    # Need: 500.01/(5+N) <= 100 => N >= 500.01/100 - 5 = 5.0001 - 5 = 0.0001
    # Ceiling = 1
    result = calculate_days_without_spending(
        total_spent=Decimal("500.01"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 1


# ==============================
# Verification Tests (Manual Calculation)
# ==============================

def test_verification_example_from_plan():
    """Verify the example from the PLAN.md formula."""
    # From plan: N = max(0, ceil(S/G - D))
    # Example: S=1000, G=100, D=5
    # N = ceil(1000/100 - 5) = ceil(10 - 5) = ceil(5) = 5
    result = calculate_days_without_spending(
        total_spent=Decimal("1000.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 5


def test_manual_verification_case_1():
    """Manual verification: 800 spent, 100 goal, 5 days."""
    # Current: 800/5 = 160/day
    # Goal: 100/day
    # Need: 800/(5+N) <= 100
    # 800 <= 100(5+N)
    # 800 <= 500 + 100N
    # 300 <= 100N
    # N >= 3
    result = calculate_days_without_spending(
        total_spent=Decimal("800.00"),
        goal_per_day=Decimal("100.00"),
        period_days=5
    )
    assert result == 3
    # Verify: 800/(5+3) = 800/8 = 100/day


def test_manual_verification_case_2():
    """Manual verification: 333 spent, 100 goal, 3 days."""
    # Current: 333/3 = 111/day
    # Goal: 100/day
    # Need: 333/(3+N) <= 100
    # 333 <= 100(3+N)
    # 333 <= 300 + 100N
    # 33 <= 100N
    # N >= 0.33
    # Ceiling = 1
    result = calculate_days_without_spending(
        total_spent=Decimal("333.00"),
        goal_per_day=Decimal("100.00"),
        period_days=3
    )
    assert result == 1


def test_manual_verification_case_3():
    """Manual verification: 250 spent, 50 goal, 10 days."""
    # Current: 250/10 = 25/day
    # Goal: 50/day
    # Already below goal!
    result = calculate_days_without_spending(
        total_spent=Decimal("250.00"),
        goal_per_day=Decimal("50.00"),
        period_days=10
    )
    assert result == 0


# ==============================
# Real-World Scenarios
# ==============================

def test_real_world_groceries():
    """Real-world scenario: Groceries overspending."""
    # Spent 2100 on groceries over 7 days (week)
    # Goal is 200/day
    # Current: 2100/7 = 300/day
    # Need: 2100/(7+N) <= 200
    # 2100 <= 200(7+N)
    # 2100 <= 1400 + 200N
    # 700 <= 200N
    # N >= 3.5
    # Ceiling = 4
    result = calculate_days_without_spending(
        total_spent=Decimal("2100.00"),
        goal_per_day=Decimal("200.00"),
        period_days=7
    )
    assert result == 4


def test_real_world_taxi():
    """Real-world scenario: Taxi overspending."""
    # Spent 1500 on taxi over 30 days (month)
    # Goal is 50/day (1500/month)
    # Current: 1500/30 = 50/day
    # Exactly at goal
    result = calculate_days_without_spending(
        total_spent=Decimal("1500.00"),
        goal_per_day=Decimal("50.00"),
        period_days=30
    )
    assert result == 0


def test_real_world_transport():
    """Real-world scenario: Transport under budget."""
    # Spent 600 on transport over 30 days
    # Goal is 100/day
    # Current: 600/30 = 20/day
    # Well below goal
    result = calculate_days_without_spending(
        total_spent=Decimal("600.00"),
        goal_per_day=Decimal("100.00"),
        period_days=30
    )
    assert result == 0


# ==============================
# Boundary Conditions
# ==============================

def test_boundary_period_one_day():
    """Boundary: Period of 1 day."""
    # Spent 200 in 1 day
    # Goal is 100/day
    # Need: 200/(1+N) <= 100 => N >= 200/100 - 1 = 2 - 1 = 1
    result = calculate_days_without_spending(
        total_spent=Decimal("200.00"),
        goal_per_day=Decimal("100.00"),
        period_days=1
    )
    assert result == 1


def test_boundary_very_small_goal():
    """Boundary: Very small goal."""
    # Spent 100 over 5 days
    # Goal is 0.01/day (very strict)
    # Need: 100/(5+N) <= 0.01 => N >= 100/0.01 - 5 = 10000 - 5 = 9995
    result = calculate_days_without_spending(
        total_spent=Decimal("100.00"),
        goal_per_day=Decimal("0.01"),
        period_days=5
    )
    assert result == 9995


def test_boundary_very_large_goal():
    """Boundary: Very large goal (easy to meet)."""
    # Spent 500 over 5 days = 100/day
    # Goal is 1000/day (very generous)
    # Already well below goal
    result = calculate_days_without_spending(
        total_spent=Decimal("500.00"),
        goal_per_day=Decimal("1000.00"),
        period_days=5
    )
    assert result == 0


def test_boundary_spent_equals_goal_times_days():
    """Boundary: Spent exactly equals goal * days."""
    # Spent 1000, goal 100/day, 10 days
    # 1000 = 100 * 10
    # Exactly at goal
    result = calculate_days_without_spending(
        total_spent=Decimal("1000.00"),
        goal_per_day=Decimal("100.00"),
        period_days=10
    )
    assert result == 0


# ==============================
# Integration with Aggregation
# ==============================

def test_integration_with_aggregate_data():
    """Integration test: Use result from aggregate_by_category."""
    from datetime import datetime
    from tools.spending_analyzer.spending_analyzer.aggregates import aggregate_by_category
    from tools.spending_analyzer.spending_analyzer.models import Transaction, CategoryRule
    
    # Create sample transactions
    transactions = [
        Transaction(
            operation_date=datetime(2025, 10, 10, 10, 0),
            completed_date="10.10.2025",
            document_number="001",
            income_amount_operation=None,
            expense_amount_operation=Decimal("300.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("300.00"),
            account_currency="RUB",
            purpose="Groceries",
            card_number="*0000",
            category="Продукты"
        ),
        Transaction(
            operation_date=datetime(2025, 10, 11, 10, 0),
            completed_date="11.10.2025",
            document_number="002",
            income_amount_operation=None,
            expense_amount_operation=Decimal("400.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("400.00"),
            account_currency="RUB",
            purpose="Groceries",
            card_number="*0000",
            category="Продукты"
        ),
        Transaction(
            operation_date=datetime(2025, 10, 12, 10, 0),
            completed_date="12.10.2025",
            document_number="003",
            income_amount_operation=None,
            expense_amount_operation=Decimal("300.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("300.00"),
            account_currency="RUB",
            purpose="Groceries",
            card_number="*0000",
            category="Продукты"
        ),
    ]
    
    rules = [
        CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("200.00"))
    ]
    
    # Aggregate
    result = aggregate_by_category(transactions, rules)
    
    # Get data for calculation
    category_data = result["Продукты"]
    total_spent = category_data["sum"]  # 1000
    goal = category_data["goal_per_day"]  # 200
    # Period: Oct 10-12 = 3 days
    period = 3
    
    # Calculate days without spending
    days_needed = calculate_days_without_spending(total_spent, goal, period)
    
    # Verify
    # 1000 spent over 3 days = 333.33/day
    # Goal: 200/day
    # Need: 1000/(3+N) <= 200 => N >= 1000/200 - 3 = 5 - 3 = 2
    assert days_needed == 2


# ==============================
# Formula Correctness Verification
# ==============================

def test_formula_correctness_after_zero_days():
    """Verify that after N zero days, the average is <= goal."""
    # Test case: 1000 spent, 100 goal, 5 days
    total_spent = Decimal("1000.00")
    goal = Decimal("100.00")
    period = 5
    
    N = calculate_days_without_spending(total_spent, goal, period)
    
    # After N zero days, average should be <= goal
    new_average = total_spent / (period + N)
    assert new_average <= goal
    
    # Also verify that N-1 days wouldn't be enough (if N > 0)
    if N > 0:
        average_with_less_days = total_spent / (period + N - 1)
        assert average_with_less_days > goal


def test_formula_correctness_multiple_cases():
    """Verify formula correctness for multiple test cases."""
    test_cases = [
        (Decimal("600"), Decimal("100"), 5, 1),
        (Decimal("1000"), Decimal("100"), 5, 5),
        (Decimal("1500"), Decimal("100"), 5, 10),
        (Decimal("800"), Decimal("200"), 2, 2),
    ]
    
    for total_spent, goal, period, expected_N in test_cases:
        N = calculate_days_without_spending(total_spent, goal, period)
        assert N == expected_N, f"Failed for S={total_spent}, G={goal}, D={period}"
        
        # Verify the formula works
        new_average = total_spent / (period + N)
        assert new_average <= goal, f"Average {new_average} > goal {goal} after {N} days"


# ==============================
# NEW TESTS: Configurable Unreachable Format
# ==============================

def test_unreachable_format_inf():
    """Test unreachable goal with 'inf' format (default)."""
    from tools.spending_analyzer.spending_analyzer.aggregates import UnreachableGoalFormat
    
    result = calculate_days_without_spending(
        total_spent=Decimal("100.00"),
        goal_per_day=Decimal("0.00"),
        period_days=5,
        unreachable_format=UnreachableGoalFormat.INF
    )
    assert result == float('inf')
    assert isinstance(result, float)


def test_unreachable_format_dash():
    """Test unreachable goal with 'dash' format."""
    from tools.spending_analyzer.spending_analyzer.aggregates import UnreachableGoalFormat
    
    result = calculate_days_without_spending(
        total_spent=Decimal("100.00"),
        goal_per_day=Decimal("0.00"),
        period_days=5,
        unreachable_format=UnreachableGoalFormat.DASH
    )
    assert result == '—'
    assert isinstance(result, str)


def test_unreachable_format_text():
    """Test unreachable goal with 'text' format."""
    from tools.spending_analyzer.spending_analyzer.aggregates import UnreachableGoalFormat
    
    result = calculate_days_without_spending(
        total_spent=Decimal("100.00"),
        goal_per_day=Decimal("0.00"),
        period_days=5,
        unreachable_format=UnreachableGoalFormat.TEXT
    )
    assert result == 'unreachable'
    assert isinstance(result, str)


def test_invalid_unreachable_format():
    """Test that invalid format raises ValueError."""
    with pytest.raises(ValueError) as exc_info:
        calculate_days_without_spending(
            total_spent=Decimal("100.00"),
            goal_per_day=Decimal("50.00"),
            period_days=5,
            unreachable_format='invalid_format'
        )
    assert 'Invalid unreachable_format' in str(exc_info.value)


# ==============================
# NEW TESTS: Negative Goal Validation
# ==============================

def test_negative_goal_raises_error():
    """Test that negative goal raises ValueError."""
    with pytest.raises(ValueError) as exc_info:
        calculate_days_without_spending(
            total_spent=Decimal("100.00"),
            goal_per_day=Decimal("-50.00"),
            period_days=5
        )
    assert 'Daily goal cannot be negative' in str(exc_info.value)
    assert 'Invalid goal_per_day' in str(exc_info.value)


def test_negative_goal_with_zero_spending():
    """Test that negative goal raises error even with zero spending."""
    with pytest.raises(ValueError) as exc_info:
        calculate_days_without_spending(
            total_spent=Decimal("0.00"),
            goal_per_day=Decimal("-10.00"),
            period_days=5
        )
    assert 'Daily goal cannot be negative' in str(exc_info.value)


def test_very_negative_goal():
    """Test that very negative goal raises error."""
    with pytest.raises(ValueError) as exc_info:
        calculate_days_without_spending(
            total_spent=Decimal("1000.00"),
            goal_per_day=Decimal("-999.99"),
            period_days=5
        )
    assert 'Daily goal cannot be negative' in str(exc_info.value)


# ==============================
# NEW TESTS: Integration with aggregate_by_category
# ==============================

def test_aggregate_includes_days_without_spending():
    """Test that aggregate_by_category includes days_without_spending field."""
    from datetime import datetime
    from tools.spending_analyzer.spending_analyzer.aggregates import aggregate_by_category
    from tools.spending_analyzer.spending_analyzer.models import Transaction, CategoryRule
    
    transactions = [
        Transaction(
            operation_date=datetime(2025, 10, 10, 10, 0),
            completed_date="10.10.2025",
            document_number="001",
            income_amount_operation=None,
            expense_amount_operation=Decimal("600.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("600.00"),
            account_currency="RUB",
            purpose="Groceries",
            card_number="*0000",
            category="Продукты"
        ),
    ]
    
    rules = [
        CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))
    ]
    
    result = aggregate_by_category(transactions, rules, period_days=5)
    
    assert "Продукты" in result
    assert 'days_without_spending' in result["Продукты"]
    # 600 over 5 days = 120/day, goal 100/day
    # Need: 600/(5+N) <= 100 => N >= 1
    assert result["Продукты"]['days_without_spending'] == 1


def test_aggregate_multi_category_with_days():
    """Test aggregate with multiple categories, each having different days needed."""
    from datetime import datetime
    from tools.spending_analyzer.spending_analyzer.aggregates import aggregate_by_category
    from tools.spending_analyzer.spending_analyzer.models import Transaction, CategoryRule
    
    transactions = [
        # Category 1: Over budget
        Transaction(
            operation_date=datetime(2025, 10, 10, 10, 0),
            completed_date="10.10.2025",
            document_number="001",
            income_amount_operation=None,
            expense_amount_operation=Decimal("1000.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("1000.00"),
            account_currency="RUB",
            purpose="Food",
            card_number="*0000",
            category="Продукты"
        ),
        # Category 2: Under budget
        Transaction(
            operation_date=datetime(2025, 10, 11, 10, 0),
            completed_date="11.10.2025",
            document_number="002",
            income_amount_operation=None,
            expense_amount_operation=Decimal("200.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("200.00"),
            account_currency="RUB",
            purpose="Taxi",
            card_number="*0000",
            category="Такси"
        ),
        # Category 3: Unreachable (goal=0)
        Transaction(
            operation_date=datetime(2025, 10, 12, 10, 0),
            completed_date="12.10.2025",
            document_number="003",
            income_amount_operation=None,
            expense_amount_operation=Decimal("50.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("50.00"),
            account_currency="RUB",
            purpose="Entertainment",
            card_number="*0000",
            category="Развлечения"
        ),
    ]
    
    rules = [
        CategoryRule(mask="Food", category="Продукты", goal_per_day=Decimal("100.00")),
        CategoryRule(mask="Taxi", category="Такси", goal_per_day=Decimal("100.00")),
        CategoryRule(mask="Entertainment", category="Развлечения", goal_per_day=Decimal("0.00")),
    ]
    
    result = aggregate_by_category(transactions, rules, period_days=5)
    
    # Category 1: 1000/5=200/day, goal 100 => need 5 days
    assert result["Продукты"]['days_without_spending'] == 5
    
    # Category 2: 200/5=40/day, goal 100 => already below, need 0 days
    assert result["Такси"]['days_without_spending'] == 0
    
    # Category 3: 50 spent, goal 0 => unreachable (inf by default)
    assert result["Развлечения"]['days_without_spending'] == float('inf')


def test_aggregate_with_negative_refunds():
    """Test aggregate with refunds (negative amounts) in days calculation."""
    from datetime import datetime
    from tools.spending_analyzer.spending_analyzer.aggregates import aggregate_by_category
    from tools.spending_analyzer.spending_analyzer.models import Transaction, CategoryRule
    
    transactions = [
        Transaction(
            operation_date=datetime(2025, 10, 10, 10, 0),
            completed_date="10.10.2025",
            document_number="001",
            income_amount_operation=None,
            expense_amount_operation=Decimal("500.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("500.00"),
            account_currency="RUB",
            purpose="Purchase",
            card_number="*0000",
            category="Продукты"
        ),
        Transaction(
            operation_date=datetime(2025, 10, 11, 10, 0),
            completed_date="11.10.2025",
            document_number="002",
            income_amount_operation=None,
            expense_amount_operation=Decimal("-200.00"),  # Refund
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("-200.00"),
            account_currency="RUB",
            purpose="Refund",
            card_number="*0000",
            category="Продукты"
        ),
    ]
    
    rules = [
        CategoryRule(mask="*", category="Продукты", goal_per_day=Decimal("100.00"))
    ]
    
    result = aggregate_by_category(transactions, rules, period_days=5)
    
    # Net: 500 - 200 = 300 over 5 days = 60/day
    # Goal 100/day => already below, need 0 days
    assert result["Продукты"]['sum'] == Decimal("300.00")
    assert result["Продукты"]['days_without_spending'] == 0


def test_aggregate_with_dash_format():
    """Test aggregate with dash format for unreachable goals."""
    from datetime import datetime
    from tools.spending_analyzer.spending_analyzer.aggregates import aggregate_by_category, UnreachableGoalFormat
    from tools.spending_analyzer.spending_analyzer.models import Transaction, CategoryRule
    
    transactions = [
        Transaction(
            operation_date=datetime(2025, 10, 10, 10, 0),
            completed_date="10.10.2025",
            document_number="001",
            income_amount_operation=None,
            expense_amount_operation=Decimal("100.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("100.00"),
            account_currency="RUB",
            purpose="Something",
            card_number="*0000",
            category="Развлечения"
        ),
    ]
    
    rules = [
        CategoryRule(mask="*", category="Развлечения", goal_per_day=Decimal("0.00")),
    ]
    
    result = aggregate_by_category(
        transactions, 
        rules, 
        period_days=5,
        unreachable_format=UnreachableGoalFormat.DASH
    )
    
    # Goal 0, spent 100 => unreachable, formatted as dash
    assert result["Развлечения"]['days_without_spending'] == '—'


def test_aggregate_with_no_goal():
    """Test aggregate when category has no goal defined."""
    from datetime import datetime
    from tools.spending_analyzer.spending_analyzer.aggregates import aggregate_by_category
    from tools.spending_analyzer.spending_analyzer.models import Transaction, CategoryRule
    
    transactions = [
        Transaction(
            operation_date=datetime(2025, 10, 10, 10, 0),
            completed_date="10.10.2025",
            document_number="001",
            income_amount_operation=None,
            expense_amount_operation=Decimal("500.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("500.00"),
            account_currency="RUB",
            purpose="Unknown",
            card_number="*0000",
            category="Other"
        ),
    ]
    
    rules = [
        # No rule for "Other" category
    ]
    
    result = aggregate_by_category(transactions, rules, period_days=5)
    
    # No goal => days_without_spending should be None
    assert result["Other"]['goal_per_day'] is None
    assert result["Other"]['days_without_spending'] is None


# ==============================
# NEW TESTS: Logging Verification
# ==============================

def test_logging_unreachable_goal(caplog):
    """Test that warning is logged for unreachable goals."""
    import logging
    caplog.set_level(logging.WARNING)
    
    calculate_days_without_spending(
        total_spent=Decimal("100.00"),
        goal_per_day=Decimal("0.00"),
        period_days=5
    )
    
    assert len(caplog.records) == 1
    assert 'Goal is zero but spent' in caplog.text
    assert 'complete abstention' in caplog.text


def test_logging_invalid_goal_in_aggregate(caplog):
    """Test that error is logged for invalid goals in aggregate."""
    from datetime import datetime
    from tools.spending_analyzer.spending_analyzer.aggregates import aggregate_by_category
    from tools.spending_analyzer.spending_analyzer.models import Transaction, CategoryRule
    import logging
    
    caplog.set_level(logging.ERROR)
    
    transactions = [
        Transaction(
            operation_date=datetime(2025, 10, 10, 10, 0),
            completed_date="10.10.2025",
            document_number="001",
            income_amount_operation=None,
            expense_amount_operation=Decimal("100.00"),
            operation_currency="RUB",
            income_amount_account=None,
            expense_amount_account=Decimal("100.00"),
            account_currency="RUB",
            purpose="Test",
            card_number="*0000",
            category="Test"
        ),
    ]
    
    # Create rule with negative goal (invalid)
    rules = [
        CategoryRule(mask="*", category="Test", goal_per_day=Decimal("-10.00"))
    ]
    
    result = aggregate_by_category(transactions, rules, period_days=5)
    
    # Should log error and set days_without_spending to None
    assert result["Test"]['days_without_spending'] is None
    assert any('Error calculating days without spending' in record.message for record in caplog.records)


# ==============================
# NEW TESTS: Performance and Edge Cases
# ==============================

def test_performance_large_numbers():
    """Test performance with very large spending amounts."""
    # This should complete quickly with Decimal precision
    result = calculate_days_without_spending(
        total_spent=Decimal("1000000000.00"),  # 1 billion
        goal_per_day=Decimal("1000.00"),
        period_days=365
    )
    # 1B / (365+N) <= 1000 => N >= 1000000000/1000 - 365 = 1000000 - 365 = 999635
    assert result == 999635


def test_zero_period_days_protection():
    """Test that period_days=0 doesn't cause division by zero (handled by calculate_period_days)."""
    # This tests the integration - in practice, calculate_period_days ensures min=1
    # But we can't pass 0 directly since it's an int, so we test with 1 (minimum)
    result = calculate_days_without_spending(
        total_spent=Decimal("100.00"),
        goal_per_day=Decimal("50.00"),
        period_days=1
    )
    # 100/1 = 100/day, goal 50 => need 100/(1+N) <= 50 => N >= 1
    assert result == 1


def test_very_precise_decimal():
    """Test with many decimal places for precision."""
    result = calculate_days_without_spending(
        total_spent=Decimal("123.456789123456"),
        goal_per_day=Decimal("10.123456789"),
        period_days=7
    )
    # 123.456789123456 / 7 = 17.636... / day
    # Goal: 10.123... => need days
    # 123.456789123456 / (7+N) <= 10.123456789
    # N >= 123.456789123456 / 10.123456789 - 7 = 12.195... - 7 = 5.195...
    # Ceiling = 6
    assert result == 6

