"""Tests for Stage 8: Report formatting and output."""

import os
import sys
import json
import csv
from pathlib import Path
from datetime import datetime
from decimal import Decimal
import pytest
import math

# Ensure project root is on sys.path for 'tools.spending_analyzer' package imports
_THIS_FILE = Path(__file__).resolve()
_PROJECT_ROOT = _THIS_FILE.parents[3]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from tools.spending_analyzer.spending_analyzer.reporters import (
    format_amount,
    format_days_without_spending,
    format_table_report,
    format_json_report,
    format_csv_report,
    collect_unassigned_purposes,
)
from tools.spending_analyzer.spending_analyzer.models import Transaction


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
# format_amount Tests
# ==============================

def test_format_amount_basic_rub():
    """Test basic RUB formatting with separators."""
    amount = Decimal("1234.56")
    result = format_amount(amount, "RUB")
    # Should use space as thousand separator, comma as decimal, and ₽ symbol
    assert "1 234,56 ₽" in result


def test_format_amount_no_separator():
    """Test formatting without thousand separator."""
    amount = Decimal("1234.56")
    result = format_amount(amount, "RUB", use_separator=False)
    assert "1234,56 ₽" in result


def test_format_amount_zero():
    """Test formatting zero amount."""
    amount = Decimal("0.00")
    result = format_amount(amount, "RUB")
    assert "0,00 ₽" in result


def test_format_amount_negative():
    """Test formatting negative amount."""
    amount = Decimal("-500.00")
    result = format_amount(amount, "RUB")
    assert "-500,00 ₽" in result


def test_format_amount_large_number():
    """Test formatting large number with multiple thousand separators."""
    amount = Decimal("1234567.89")
    result = format_amount(amount, "RUB")
    assert "1 234 567,89 ₽" in result


def test_format_amount_usd():
    """Test USD currency symbol."""
    amount = Decimal("100.00")
    result = format_amount(amount, "USD")
    assert "$" in result


def test_format_amount_decimal_places():
    """Test custom decimal places."""
    amount = Decimal("123.456")
    result = format_amount(amount, "RUB", decimal_places=3)
    assert "123,456 ₽" in result


def test_format_amount_dot_separator():
    amount = Decimal("1234.56")
    result = format_amount(amount, "RUB", decimal_separator='.')
    assert "1 234.56 ₽" in result


# ==============================
# format_days_without_spending Tests
# ==============================

def test_format_days_without_spending_int():
    """Test formatting integer days."""
    result = format_days_without_spending(5)
    assert result == "5"


def test_format_days_without_spending_inf():
    """Test formatting infinity."""
    result = format_days_without_spending(float('inf'))
    assert result == "∞"


def test_format_days_without_spending_string():
    """Test formatting string values."""
    result = format_days_without_spending("unreachable")
    assert result == "unreachable"


def test_format_days_without_spending_none():
    """Test formatting None."""
    result = format_days_without_spending(None)
    assert result == "—"


# ==============================
# format_table_report Tests
# ==============================

def test_format_table_report_basic():
    """Test basic table formatting."""
    aggregates = {
        'by_category': {
            'Продукты': {
                'sum': Decimal("1000.00"),
                'count': 5,
                'average_per_day': Decimal("100.00"),
                'goal_per_day': Decimal("200.00"),
                'delta_to_goal': Decimal("-100.00"),
                'days_without_spending': 0,
            }
        },
        'total_sum': Decimal("1000.00"),
        'total_count': 5,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-10',
        'period_days': 10,
        'filters': {},
    }
    
    result = format_table_report(aggregates, period_info, "RUB")
    
    # Check for key elements
    assert "EXPENSE ANALYSIS REPORT" in result
    assert "Period: 2025-10-01 to 2025-10-10 (10 days)" in result
    assert "Currency: RUB" in result
    assert "EXPENSES BY CATEGORY" in result
    assert "Продукты" in result
    assert "1 000,00 ₽" in result  # Total sum
    assert "100,00 ₽" in result  # Average per day


def test_format_table_report_with_unassigned():
    """Test table with unassigned purposes."""
    aggregates = {
        'by_category': {},
        'total_sum': Decimal("500.00"),
        'total_count': 2,
        'unassigned_purposes': [
            ("Unknown payment", Decimal("300.00")),
            ("Another payment", Decimal("200.00")),
        ],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-05',
        'period_days': 5,
        'filters': {},
    }
    
    result = format_table_report(aggregates, period_info, "RUB", show_unassigned=True)
    
    assert "UNASSIGNED PURPOSES" in result
    assert "Unknown payment" in result
    assert "300,00 ₽" in result


def test_format_table_report_with_date_aggregation():
    """Test table with date aggregation."""
    aggregates = {
        'by_category': {},
        'by_date': {
            '2025-10-01': Decimal("100.00"),
            '2025-10-02': Decimal("200.00"),
        },
        'total_sum': Decimal("300.00"),
        'total_count': 2,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-02',
        'period_days': 2,
        'filters': {},
    }
    
    result = format_table_report(aggregates, period_info, "RUB")
    
    assert "EXPENSES BY DATE" in result
    assert "2025-10-01" in result
    assert "2025-10-02" in result


def test_format_table_report_no_category_goal():
    """Test table formatting when category has no goal."""
    aggregates = {
        'by_category': {
            'Other': {
                'sum': Decimal("500.00"),
                'count': 3,
                'average_per_day': Decimal("50.00"),
                'goal_per_day': None,
                'delta_to_goal': None,
                'days_without_spending': None,
            }
        },
        'total_sum': Decimal("500.00"),
        'total_count': 3,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-10',
        'period_days': 10,
        'filters': {},
    }
    
    result = format_table_report(aggregates, period_info, "RUB")
    
    # Should show dashes for missing goal data
    assert "Other" in result
    assert "—" in result


def test_format_table_report_long_category_name():
    """Test table with long category names (should be truncated)."""
    aggregates = {
        'by_category': {
            'VeryLongCategoryNameThatExceedsTwentyFourCharacters': {
                'sum': Decimal("100.00"),
                'count': 1,
                'average_per_day': Decimal("10.00"),
                'goal_per_day': None,
                'delta_to_goal': None,
                'days_without_spending': None,
            }
        },
        'total_sum': Decimal("100.00"),
        'total_count': 1,
        'unassigned_purposes': [],
    }

    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-10',
        'period_days': 10,
        'filters': {},
    }

    result = format_table_report(aggregates, period_info, "RUB")

    # Should truncate long names to fit column width
    assert len(result.split('\n')[0]) <= 100  # Reasonable line length


def test_format_table_report_average_categorized_per_day():
    """Test that average categorized per day is calculated correctly."""
    aggregates = {
        'by_category': {
            'Other': {
                'sum': Decimal("600.00"),  # Uncategorised expenses
                'count': 2,
                'average_per_day': Decimal("30.00"),
                'goal_per_day': None,
                'delta_to_goal': None,
                'days_without_spending': None,
            },
            'Продукты': {
                'sum': Decimal("200.00"),  # Categorised expenses
                'count': 4,
                'average_per_day': Decimal("10.00"),
                'goal_per_day': Decimal("50.00"),
                'delta_to_goal': Decimal("-40.00"),
                'days_without_spending': 0,
            },
            'Транспорт': {
                'sum': Decimal("100.00"),  # Categorised expenses
                'count': 2,
                'average_per_day': Decimal("5.00"),
                'goal_per_day': Decimal("20.00"),
                'delta_to_goal': Decimal("-15.00"),
                'days_without_spending': 0,
            }
        },
        'total_sum': Decimal("900.00"),  # 600 + 200 + 100
        'total_count': 8,
        'unassigned_purposes': [],
    }

    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-20',
        'period_days': 20,
        'filters': {},
    }

    result = format_table_report(aggregates, period_info, "RUB")

    # Check that "Average categorized/day" line exists
    assert "Average categorized/day:" in result

    # Calculate expected: (200 + 100) / 20 = 300 / 20 = 15.00
    assert "15,00 ₽" in result

    # Verify the line appears in SUMMARY section
    lines = result.split('\n')
    summary_section = []
    in_summary = False
    for line in lines:
        if 'SUMMARY' in line:
            in_summary = True
            continue
        elif in_summary and line.strip() == '':
            break
        elif in_summary:
            summary_section.append(line)

    summary_text = '\n'.join(summary_section)
    assert "Average categorized/day:" in summary_text


def test_format_table_report_average_categorized_all_other():
    """Test average categorized per day when all expenses are in 'Other' category."""
    aggregates = {
        'by_category': {
            'Other': {
                'sum': Decimal("1000.00"),  # All expenses uncategorised
                'count': 10,
                'average_per_day': Decimal("50.00"),
                'goal_per_day': None,
                'delta_to_goal': None,
                'days_without_spending': None,
            }
        },
        'total_sum': Decimal("1000.00"),
        'total_count': 10,
        'unassigned_purposes': [],
    }

    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-20',
        'period_days': 20,
        'filters': {},
    }

    result = format_table_report(aggregates, period_info, "RUB")

    # When all expenses are "Other", categorized average should be 0
    assert "Average categorized/day:" in result
    assert "0,00 ₽" in result


def test_format_table_report_average_categorized_no_other():
    """Test average categorized per day when there are no 'Other' expenses."""
    aggregates = {
        'by_category': {
            'Продукты': {
                'sum': Decimal("500.00"),
                'count': 5,
                'average_per_day': Decimal("25.00"),
                'goal_per_day': Decimal("100.00"),
                'delta_to_goal': Decimal("-75.00"),
                'days_without_spending': 0,
            },
            'Транспорт': {
                'sum': Decimal("300.00"),
                'count': 3,
                'average_per_day': Decimal("15.00"),
                'goal_per_day': Decimal("50.00"),
                'delta_to_goal': Decimal("-35.00"),
                'days_without_spending': 0,
            }
        },
        'total_sum': Decimal("800.00"),  # 500 + 300
        'total_count': 8,
        'unassigned_purposes': [],
    }

    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-20',
        'period_days': 20,
        'filters': {},
    }

    result = format_table_report(aggregates, period_info, "RUB")

    # When no "Other" category, categorized average equals total average
    # (500 + 300) / 20 = 800 / 20 = 40.00
    assert "Average categorized/day:" in result
    assert "40,00 ₽" in result


def test_table_golden():
    """Test complete flow: transactions -> aggregates -> table report."""
    # This would be a full integration test in a real scenario
    # For now, we test the reporter functions in isolation
    pass


# ==============================
# format_json_report Tests
# ==============================

def test_format_json_report_basic():
    """Test basic JSON formatting."""
    aggregates = {
        'by_category': {
            'Продукты': {
                'sum': Decimal("1000.00"),
                'count': 5,
                'average_per_day': Decimal("100.00"),
                'goal_per_day': Decimal("200.00"),
                'delta_to_goal': Decimal("-100.00"),
                'days_without_spending': 0,
            }
        },
        'total_sum': Decimal("1000.00"),
        'total_count': 5,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-10',
        'period_days': 10,
        'filters': {},
    }
    
    result = format_json_report(aggregates, period_info, "RUB")
    
    # Should be valid JSON
    data = json.loads(result)
    
    # Check structure
    assert 'period' in data
    assert 'currency' in data
    assert 'summary' in data
    assert 'by_category' in data
    assert data['currency'] == 'RUB'
    assert data['period']['period_days'] == 10
    assert 'Продукты' in data['by_category']


def test_format_json_report_with_infinity():
    """Test JSON formatting with infinity values."""
    aggregates = {
        'by_category': {
            'Test': {
                'sum': Decimal("100.00"),
                'count': 1,
                'average_per_day': Decimal("10.00"),
                'goal_per_day': Decimal("0.00"),
                'delta_to_goal': Decimal("10.00"),
                'days_without_spending': float('inf'),
            }
        },
        'total_sum': Decimal("100.00"),
        'total_count': 1,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-10',
        'period_days': 10,
        'filters': {},
    }
    
    result = format_json_report(aggregates, period_info, "RUB")
    data = json.loads(result)
    
    # Infinity should be serialized as "inf" string
    assert math.isinf(data['by_category']['Test']['days_without_spending']) and data['by_category']['Test']['days_without_spending'] > 0


def test_format_json_report_with_unassigned():
    """Test JSON formatting with unassigned purposes."""
    aggregates = {
        'by_category': {},
        'total_sum': Decimal("500.00"),
        'total_count': 2,
        'unassigned_purposes': [
            ("Unknown", Decimal("300.00")),
            ("Another", Decimal("200.00")),
        ],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-05',
        'period_days': 5,
        'filters': {},
    }
    
    result = format_json_report(aggregates, period_info, "RUB")
    data = json.loads(result)
    
    assert 'unassigned_purposes' in data
    assert len(data['unassigned_purposes']) == 2
    assert data['unassigned_purposes'][0]['purpose'] == "Unknown"
    assert data['unassigned_purposes'][0]['total'] == 300.0


def test_format_json_with_formatted():
    """Test JSON formatting with formatted fields."""
    aggregates = {
        'by_category': {
            'Test': {
                'sum': Decimal("100.00"),
                'count': 1,
                'average_per_day': Decimal("10.00"),
                'goal_per_day': Decimal("20.00"),
                'delta_to_goal': Decimal("-10.00"),
                'days_without_spending': 0,
            }
        },
        'by_date': {
            '2025-10-01': {'sum': Decimal("100.00"), 'count': 1},
        },
        'total_sum': Decimal("100.00"),
        'total_count': 1,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-10',
        'period_days': 10,
        'filters': {},
    }
    
    result = format_json_report(aggregates, period_info, "RUB")
    data = json.loads(result)
    
    assert 'formatted_sum' in data['by_category']['Test']
    assert data['by_category']['Test']['formatted_sum'] == '100,00 ₽'


# ==============================
# format_csv_report Tests
# ==============================

def test_format_csv_report_category_mode():
    """Test CSV formatting in category mode."""
    aggregates = {
        'by_category': {
            'Продукты': {
                'sum': Decimal("1000.00"),
                'count': 5,
                'average_per_day': Decimal("100.00"),
                'goal_per_day': Decimal("200.00"),
                'delta_to_goal': Decimal("-100.00"),
                'days_without_spending': 0,
            },
            'Такси': {
                'sum': Decimal("500.00"),
                'count': 3,
                'average_per_day': Decimal("50.00"),
                'goal_per_day': Decimal("150.00"),
                'delta_to_goal': Decimal("-100.00"),
                'days_without_spending': 0,
            }
        },
        'total_sum': Decimal("1500.00"),
        'total_count': 8,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-10',
        'period_days': 10,
        'filters': {},
    }
    
    result = format_csv_report(aggregates, period_info, "RUB", output_mode="category")
    
    # Parse CSV
    reader = csv.reader(result.strip().split('\n'), delimiter=';')
    rows = list(reader)
    
    # Check header
    assert rows[0][0] == 'Category'
    assert 'Sum' in rows[0]
    assert 'Goal per day' in rows[0]
    
    # Check data rows (sorted by sum descending)
    assert 'Продукты' in rows[1][0]
    assert '1 000,00' in rows[1][1]  # Formatted


def test_format_csv_report_date_mode():
    """Test CSV formatting in date mode."""
    aggregates = {
        'by_category': {},
        'by_date': {
            '2025-10-01': {'sum': Decimal("100.00"), 'count': 1},
            '2025-10-02': {'sum': Decimal("200.00"), 'count': 1},
        },
        'total_sum': Decimal("300.00"),
        'total_count': 2,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-02',
        'period_days': 2,
        'filters': {},
    }
    
    result = format_csv_report(aggregates, period_info, "RUB", output_mode="date")
    
    # Parse CSV
    reader = csv.reader(result.strip().split('\n'), delimiter=';')
    rows = list(reader)
    
    # Check header
    assert rows[0][0] == 'Date'
    assert 'Sum' in rows[0]
    
    # Check data rows
    assert '2025-10-01' in rows[1][0]
    assert '100,00' in rows[1][1]  # Formatted without symbol


def test_format_csv_report_both_mode():
    """Test CSV formatting in both mode."""
    aggregates = {
        'by_category': {
            'Test': {
                'sum': Decimal("100.00"),
                'count': 1,
                'average_per_day': Decimal("10.00"),
                'goal_per_day': None,
                'delta_to_goal': None,
                'days_without_spending': None,
            }
        },
        'by_date': {
            '2025-10-01': Decimal("100.00"),
        },
        'total_sum': Decimal("100.00"),
        'total_count': 1,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-01',
        'period_days': 1,
        'filters': {},
    }
    
    result = format_csv_report(aggregates, period_info, "RUB", output_mode="both")
    
    # Should contain both category and date sections
    assert 'Category' in result
    assert 'Date' in result


# ==============================
# collect_unassigned_purposes Tests
# ==============================

def test_collect_unassigned_purposes_basic():
    """Test collecting unassigned purposes."""
    transactions = [
        make_transaction(
            datetime(2025, 10, 1),
            "Unknown payment 1",
            Decimal("300.00"),
            category="Other"
        ),
        make_transaction(
            datetime(2025, 10, 2),
            "Unknown payment 2",
            Decimal("200.00"),
            category="Other"
        ),
        make_transaction(
            datetime(2025, 10, 3),
            "Groceries",
            Decimal("100.00"),
            category="Продукты"
        ),
    ]
    
    result = collect_unassigned_purposes(transactions, amount_source="operation", top_n=10)
    
    # Should return only "Other" category transactions, sorted by total
    assert len(result) == 2
    assert result[0][0] == "Unknown payment 1"
    assert result[0][1] == Decimal("300.00")
    assert result[1][0] == "Unknown payment 2"
    assert result[1][1] == Decimal("200.00")


def test_collect_unassigned_purposes_top_n():
    """Test limiting unassigned purposes to top N."""
    transactions = [
        make_transaction(
            datetime(2025, 10, i),
            f"Payment {i}",
            Decimal(str(i * 10)),
            category="Other"
        )
        for i in range(1, 11)
    ]
    
    result = collect_unassigned_purposes(transactions, amount_source="operation", top_n=3)
    
    # Should return only top 3 by total
    assert len(result) == 3
    assert result[0][0] == "Payment 10"  # Highest amount
    assert result[0][1] == Decimal("100.00")


def test_collect_unassigned_purposes_empty():
    """Test with no unassigned transactions."""
    transactions = [
        make_transaction(
            datetime(2025, 10, 1),
            "Groceries",
            Decimal("100.00"),
            category="Продукты"
        ),
    ]
    
    result = collect_unassigned_purposes(transactions, amount_source="operation", top_n=10)
    
    # Should return empty list
    assert len(result) == 0


def test_collect_unassigned_purposes_same_purpose_multiple_times():
    """Test aggregating same purpose multiple times."""
    transactions = [
        make_transaction(
            datetime(2025, 10, 1),
            "Unknown payment",
            Decimal("100.00"),
            category="Other"
        ),
        make_transaction(
            datetime(2025, 10, 2),
            "Unknown payment",
            Decimal("200.00"),
            category="Other"
        ),
    ]
    
    result = collect_unassigned_purposes(transactions, amount_source="operation", top_n=10)
    
    # Should aggregate by purpose
    assert len(result) == 1
    assert result[0][0] == "Unknown payment"
    assert result[0][1] == Decimal("300.00")


# ==============================
# Integration Tests
# ==============================

def test_end_to_end_table_report():
    """Test complete flow: transactions -> aggregates -> table report."""
    # This would be a full integration test in a real scenario
    # For now, we test the reporter functions in isolation
    pass


def test_all_output_formats_produce_valid_output():
    """Test that all output formats produce valid output."""
    aggregates = {
        'by_category': {
            'Test': {
                'sum': Decimal("100.00"),
                'count': 1,
                'average_per_day': Decimal("10.00"),
                'goal_per_day': Decimal("20.00"),
                'delta_to_goal': Decimal("-10.00"),
                'days_without_spending': 0,
            }
        },
        'by_date': {
            '2025-10-01': Decimal("100.00"),
        },
        'total_sum': Decimal("100.00"),
        'total_count': 1,
        'unassigned_purposes': [],
    }
    
    period_info = {
        'date_from': '2025-10-01',
        'date_to': '2025-10-10',
        'period_days': 10,
        'filters': {},
    }
    
    # Test table
    table = format_table_report(aggregates, period_info, "RUB")
    assert len(table) > 0
    assert "Test" in table
    
    # Test JSON
    json_output = format_json_report(aggregates, period_info, "RUB")
    json_data = json.loads(json_output)
    assert 'by_category' in json_data
    
    # Test CSV
    csv_output = format_csv_report(aggregates, period_info, "RUB", "both")
    assert len(csv_output) > 0
    assert "Test" in csv_output


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

