"""Report formatting and output.

Stage 8: Implements table, JSON, and CSV output formats with thousand separators,
internationalization support, and unassigned purposes reporting.
"""

import json
import csv
import io
from typing import Dict, Any, List, Optional
from decimal import Decimal
from datetime import datetime

# Global currency symbols
currency_symbols = {
    'RUB': '₽',
    'USD': '$',
    'EUR': '€',
    'GBP': '£',
}

def get_currency_symbol(currency: str) -> str:
    return currency_symbols.get(currency, currency)

def format_amount(
    amount: Decimal,
    currency: str = "RUB",
    use_separator: bool = True,
    decimal_places: int = 2,
    decimal_separator: str = ','
) -> str:
    """Format a Decimal amount with thousand separators and currency symbol.
    
    Args:
        amount: The amount to format.
        currency: Currency code (e.g., 'RUB').
        use_separator: Whether to use thousand separators.
        decimal_places: Number of decimal places to display.
        decimal_separator: ',' or '.' for decimal point.
        
    Returns:
        Formatted amount string (e.g., "1 234,56 ₽" or "1 234.56 ₽" for RUB).
    """
    # Currency symbols
    # symbol = currency_symbols.get(currency, currency) # This line is removed as per new_code
    
    # Format number
    if amount is None:
        return "—"
    if use_separator:
        # Russian-style formatting: space as thousand separator, comma as decimal
        integer_part = int(abs(amount))
        decimal_part = abs(amount) % 1
        
        # Format integer part with spaces
        integer_str = f"{integer_part:,}".replace(",", " ")
        
        # Format decimal part
        if decimal_places > 0:
            decimal_str = f"{decimal_part:.{decimal_places}f}"[2:]  # Skip "0."
            formatted = f"{integer_str}{decimal_separator}{decimal_str}"
        else:
            formatted = integer_str
        
        # Add sign if negative
        if amount < 0:
            formatted = f"-{formatted}"
    else:
        # Simple formatting
        formatted = f"{amount:.{decimal_places}f}".replace(".", decimal_separator)
    
    return f"{formatted} {get_currency_symbol(currency)}"


def format_days_without_spending(value: Any) -> str:
    """Format days without spending value for display.
    
    Args:
        value: Days value (int, float, str, or None).
        
    Returns:
        Formatted string for display.
    """
    if value is None:
        return "—"
    elif isinstance(value, str):
        return value
    elif isinstance(value, float) and value == float('inf'):
        return "∞"
    elif isinstance(value, int):
        return str(value)
    else:
        return str(value)


def format_table_report(
    aggregates: Dict[str, Any],
    period_info: dict,
    currency: str = "RUB",
    show_unassigned: bool = True,
    decimal_separator: str = ','
) -> str:
    """Format aggregates as a console table.
    
    Args:
        aggregates: Dictionary with keys:
            - 'by_category': Dict[str, dict] with category metrics
            - 'by_date': Dict[str, Decimal] with daily totals (optional)
            - 'total_sum': Total expenses (Decimal)
            - 'total_count': Total transaction count (int)
            - 'unassigned_purposes': List of (purpose, total) for uncategorized items (optional)
        period_info: Dictionary with keys:
            - 'date_from': Start date (str or datetime)
            - 'date_to': End date (str or datetime)
            - 'period_days': Number of days (int)
            - 'filters': Dict with active filters (optional)
        currency: Currency code for formatting.
        show_unassigned: Whether to show unassigned purposes block.
        decimal_separator: ',' or '.' for decimal point.
        
    Returns:
        Formatted string ready for console output.
    """
    lines = []
    
    # Header
    lines.append("=" * 80)
    lines.append("EXPENSE ANALYSIS REPORT")
    lines.append("=" * 80)
    
    # Period information
    date_from = period_info.get('date_from', 'N/A')
    date_to = period_info.get('date_to', 'N/A')
    period_days = period_info.get('period_days', 0)
    
    lines.append(f"Period: {date_from} to {date_to} ({period_days} days)")
    lines.append(f"Currency: {currency}")
    
    # Active filters
    filters = period_info.get('filters', {})
    if filters:
        lines.append("\nActive filters:")
        for key, value in filters.items():
            if value:
                lines.append(f"  - {key}: {value}")
    
    lines.append("")
    
    # Summary
    total_sum = aggregates.get('total_sum', Decimal(0))
    total_count = aggregates.get('total_count', 0)
    average_per_day = total_sum / Decimal(period_days) if period_days > 0 else Decimal(0)

    # Calculate categorized expenses (excluding "Other")
    by_category = aggregates.get('by_category', {})
    categorized_sum = Decimal(0)
    for category, data in by_category.items():
        if category != "Other":
            categorized_sum += data['sum']
    average_categorized_per_day = categorized_sum / Decimal(period_days) if period_days > 0 else Decimal(0)

    lines.append("SUMMARY")
    lines.append("-" * 80)
    lines.append(f"Total expenses:           {format_amount(total_sum, currency, use_separator=True, decimal_places=2, decimal_separator=decimal_separator)}")
    lines.append(f"Transaction count:        {total_count}")
    lines.append(f"Average per day:          {format_amount(average_per_day, currency, use_separator=False, decimal_places=2, decimal_separator=decimal_separator)}")
    lines.append(f"Average categorized/day:  {format_amount(average_categorized_per_day, currency, use_separator=False, decimal_places=2, decimal_separator=decimal_separator)}")
    lines.append("")
    
    # By category
    by_category = aggregates.get('by_category', {})
    if by_category:
        lines.append("EXPENSES BY CATEGORY")
        lines.append("-" * 80)
        
        # Table header
        header = f"{'Category':<15} {'Sum':>15} {'Goal/day':>12} {'Avg/day':>12} {'Δ':>12} {'Days⁰':>8}"
        lines.append(header)
        lines.append("-" * 84)
        
        # Sort categories by sum (descending)
        sorted_categories = sorted(
            by_category.items(),
            key=lambda x: x[1]['sum'],
            reverse=True
        )
        
        for category, data in sorted_categories:
            cat_sum = data['sum']
            goal = data.get('goal_per_day')
            avg = data['average_per_day']
            delta = data.get('delta_to_goal')
            days_zero = data.get('days_without_spending')
            
            # Format values
            sum_str = format_amount(cat_sum, currency, use_separator=True, decimal_places=2, decimal_separator=decimal_separator)
            avg_str = format_amount(avg, currency, use_separator=False, decimal_places=2, decimal_separator=decimal_separator)
            
            if goal is not None:
                goal_str = format_amount(goal, currency, use_separator=False, decimal_places=2, decimal_separator=decimal_separator)
                delta_str = format_amount(delta, currency, use_separator=False, decimal_places=2, decimal_separator=decimal_separator)
                days_str = format_days_without_spending(days_zero)
            else:
                goal_str = "—"
                delta_str = "—"
                days_str = "—"
            
            # Truncate category name if too long
            cat_display = category[:14] if len(category) > 14 else category

            row = f"{cat_display:<15} {sum_str:>15} {goal_str:>12} {avg_str:>12} {delta_str:>12} {days_str:>8}"
            lines.append(row)
        
        lines.append("")
    
    # By date (optional)
    by_date = aggregates.get('by_date', {})
    if by_date:
        lines.append("EXPENSES BY DATE")
        lines.append("-" * 80)
        
        # Table header
        header = f"{'Date':<12} {'Sum':>15} {'Count':>8}"
        lines.append(header)
        lines.append("-" * 80)
        
        # Sort by date
        sorted_dates = sorted(by_date.items())
        
        for date_str, date_data in sorted_dates:
            if isinstance(date_data, dict):
                date_sum = date_data['sum']
                date_count = date_data['count']
            else:
                date_sum = date_data
                date_count = 1  # Default for old data
            sum_str = format_amount(date_sum, currency, use_separator=True, decimal_places=2, decimal_separator=decimal_separator)
            count_str = str(date_count)
            row = f"{date_str:<12} {sum_str:>15} {count_str:>8}"
            lines.append(row)
        
        lines.append("")
    
    # Unassigned purposes
    if show_unassigned:
        unassigned = aggregates.get('unassigned_purposes', [])
        if unassigned:
            lines.append("UNASSIGNED PURPOSES (Top by expense)")
            lines.append("-" * 80)
            lines.append(f"{'Purpose':<50} {'Total':>15}")
            lines.append("-" * 80)
            
            for purpose, total in unassigned[:10]:  # Top 10
                purpose_display = purpose[:49] if len(purpose) > 49 else purpose
                total_str = format_amount(total, currency, use_separator=True, decimal_places=2, decimal_separator=decimal_separator)
                row = f"{purpose_display:<50} {total_str:>15}"
                lines.append(row)
            
            if len(unassigned) > 10:
                lines.append(f"... and {len(unassigned) - 10} more")
            lines.append("")
    
    lines.append("=" * 80)
    
    return "\n".join(lines)


def format_json_report(
    aggregates: Dict[str, Any],
    period_info: dict,
    currency: str = "RUB",
    decimal_separator: str = ','
) -> str:
    """Format aggregates as JSON.
    
    Args:
        aggregates: Dictionary with category and date aggregations.
        period_info: Dictionary with analysis period metadata.
        currency: Currency code.
        decimal_separator: ',' or '.' for decimal point.
        
    Returns:
        JSON string.
    """
    # Convert Decimal to float for JSON serialization
    def convert_value(value):
        if isinstance(value, Decimal):
            return float(value)
        elif isinstance(value, datetime):
            return value.isoformat()
        elif value == float('inf'):
            return "inf"
        elif isinstance(value, dict):
            return {k: convert_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [convert_value(item) for item in value]
        elif isinstance(value, tuple):
            return tuple(convert_value(item) for item in value)
        else:
            return value
    
    report = {
        'period': {
            'date_from': str(period_info.get('date_from', '')),
            'date_to': str(period_info.get('date_to', '')),
            'period_days': period_info.get('period_days', 0),
            'filters': period_info.get('filters', {}),
        },
        'currency': currency,
        'summary': {
            'total_sum': convert_value(aggregates.get('total_sum', Decimal(0))),
            'formatted_total_sum': format_amount(aggregates.get('total_sum', Decimal(0)), currency, decimal_separator=decimal_separator),
            'total_count': aggregates.get('total_count', 0),
            'average_per_day': convert_value(
                aggregates.get('total_sum', Decimal(0)) / 
                Decimal(max(1, period_info.get('period_days', 1)))
            ),
            'formatted_average_per_day': format_amount(
                aggregates.get('total_sum', Decimal(0)) / 
                Decimal(max(1, period_info.get('period_days', 1))),
                currency,
                decimal_separator=decimal_separator
            ),
        },
        'by_category': aggregates.get('by_category', {}),  # Don't convert yet
        'by_date': convert_value(aggregates.get('by_date', {})),
        'unassigned_purposes': [
            {'purpose': purpose, 'total': convert_value(total)}
            for purpose, total in aggregates.get('unassigned_purposes', [])
        ],
    }

    # Convert after adding formatted
    for category, data in report['by_category'].items():
        data['formatted_sum'] = format_amount(data['sum'], currency, decimal_separator=decimal_separator)
        data['formatted_average_per_day'] = format_amount(data['average_per_day'], currency, decimal_separator=decimal_separator)
        if 'goal_per_day' in data:
            data['formatted_goal_per_day'] = format_amount(data['goal_per_day'], currency, decimal_separator=decimal_separator)
        if 'delta_to_goal' in data:
            data['formatted_delta_to_goal'] = format_amount(data['delta_to_goal'], currency, decimal_separator=decimal_separator)
        if 'days_without_spending' in data:
            data['formatted_days_without_spending'] = format_days_without_spending(data['days_without_spending'])
        # Then convert numerics
        data['sum'] = float(data['sum']) if isinstance(data['sum'], Decimal) else data['sum']
        data['average_per_day'] = float(data['average_per_day']) if isinstance(data['average_per_day'], Decimal) else data['average_per_day']
        if 'goal_per_day' in data:
            data['goal_per_day'] = float(data['goal_per_day']) if isinstance(data['goal_per_day'], Decimal) else data['goal_per_day']
        if 'delta_to_goal' in data:
            data['delta_to_goal'] = float(data['delta_to_goal']) if isinstance(data['delta_to_goal'], Decimal) else data['delta_to_goal']
        if 'days_without_spending' in data:
            data['days_without_spending'] = float(data['days_without_spending']) if isinstance(data['days_without_spending'], Decimal) else data['days_without_spending']
    
    # For summary:
    total_sum = aggregates.get('total_sum', Decimal(0))
    report['summary'] = {
        'total_sum': float(total_sum),
        'formatted_total_sum': format_amount(total_sum, currency, decimal_separator=decimal_separator),
        'total_count': aggregates.get('total_count', 0),
        'average_per_day': float(
            total_sum / Decimal(max(1, period_info.get('period_days', 1)))
        ) if period_info.get('period_days', 1) > 0 else 0.0,
        'formatted_average_per_day': format_amount(
            total_sum / Decimal(max(1, period_info.get('period_days', 1))),
            currency,
            decimal_separator=decimal_separator
        ),
    }
    
    # Convert by_date if dicts
    report['by_date'] = {}
    for k, v in aggregates.get('by_date', {}).items():
        if isinstance(v, Decimal):
            report['by_date'][k] = {'sum': float(v), 'count': 1}
        else:
            report['by_date'][k] = {'sum': float(v['sum']), 'count': v['count']}
    
    # Unassigned with formatted
    report['unassigned_purposes'] = [
        {
            'purpose': purpose,
            'total': float(total),
            'formatted_total': format_amount(total, currency, decimal_separator=decimal_separator)
        }
        for purpose, total in aggregates.get('unassigned_purposes', [])
    ]
    
    return json.dumps(report, indent=2, ensure_ascii=False)


def format_csv_report(
    aggregates: Dict[str, Any],
    period_info: dict,
    currency: str = "RUB",
    output_mode: str = "category",
    decimal_separator: str = ','
) -> str:
    """Format aggregates as CSV.
    
    Args:
        aggregates: Dictionary with category and date aggregations.
        period_info: Dictionary with analysis period metadata.
        currency: Currency code.
        output_mode: What to output - 'category', 'date', or 'both'.
        decimal_separator: ',' or '.' for decimal point.
        
    Returns:
        CSV string.
    """
    output = io.StringIO()
    
    if output_mode in ('category', 'both'):
        # Category CSV
        writer = csv.writer(output, delimiter=';')
        writer.writerow([
            'Category',
            'Sum',
            'Count',
            'Average per day',
            'Goal per day',
            'Delta to goal',
            'Days without spending',
            'Currency'
        ])
        
        by_category = aggregates.get('by_category', {})
        sorted_categories = sorted(
            by_category.items(),
            key=lambda x: x[1]['sum'],
            reverse=True
        )
        
        for category, data in sorted_categories:
            writer.writerow([
                category,
                format_amount(data['sum'], currency, decimal_places=2, decimal_separator=decimal_separator).replace(f" {get_currency_symbol(currency)}", ''),
                data['count'],
                format_amount(data['average_per_day'], currency, decimal_separator=decimal_separator).replace(f" {get_currency_symbol(currency)}", ''),
                format_amount(data.get('goal_per_day'), currency, decimal_separator=decimal_separator).replace(f" {get_currency_symbol(currency)}", '') if data.get('goal_per_day') is not None else '',
                format_amount(data.get('delta_to_goal'), currency, decimal_separator=decimal_separator).replace(f" {get_currency_symbol(currency)}", '') if data.get('delta_to_goal') is not None else '',
                format_days_without_spending(data.get('days_without_spending')),
                currency
            ])
        
        output.write('\n')
    
    if output_mode in ('date', 'both'):
        # Date CSV
        if output_mode == 'both':
            output.write('\n')
        
        writer = csv.writer(output, delimiter=';')
        writer.writerow(['Date', 'Sum', 'Currency'])
        
        by_date = aggregates.get('by_date', {})
        for date_str, date_data in sorted(by_date.items()):
            if isinstance(date_data, Decimal):
                date_sum = date_data
            else:
                date_sum = date_data['sum']
            writer.writerow([date_str, format_amount(date_sum, currency, use_separator=True, decimal_places=2, decimal_separator=decimal_separator).replace(f" {get_currency_symbol(currency)}", ''), currency])
    
    return output.getvalue()


def collect_unassigned_purposes(
    transactions: List[Any],
    amount_source: str = "operation",
    top_n: int = 10
) -> List[tuple]:
    """Collect unassigned purposes (category='Other') with their totals.
    
    Args:
        transactions: List of Transaction objects.
        amount_source: Which amount to use ('operation' or 'account').
        top_n: Number of top purposes to return.
        
    Returns:
        List of (purpose, total) tuples sorted by total (descending).
    """
    from collections import defaultdict
    
    unassigned_totals = defaultdict(lambda: Decimal(0))
    
    for txn in transactions:
        if txn.category == "Other":
            if amount_source == "operation":
                expense = txn.expense_amount_operation or Decimal(0)
            else:
                expense = txn.expense_amount_account or Decimal(0)
            
            unassigned_totals[txn.purpose] += expense
    
    # Sort by total (descending)
    sorted_purposes = sorted(
        unassigned_totals.items(),
        key=lambda x: x[1],
        reverse=True
    )
    
    return sorted_purposes if top_n <= 0 else sorted_purposes[:top_n]
