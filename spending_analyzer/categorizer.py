"""Expense categorization logic.

Implements rule parsing from categories.rules and category assignment
using glob patterns or regex matching.
"""

from __future__ import annotations

import re
import fnmatch
import logging
from pathlib import Path
from decimal import Decimal, InvalidOperation
from typing import List, Literal
from collections import Counter

from .models import CategoryRule, Transaction

logger = logging.getLogger(__name__)


def load_rules(config_path: str, *, strict: bool = False) -> List[CategoryRule]:
    """Load and parse category rules from config file.
    
    Args:
        config_path: Path to categories.rules file.
        strict: If True, treat parsing errors as critical (raise ValueError).
                If False (default), skip invalid lines with warnings.
        
    Returns:
        List of CategoryRule objects (ordered by priority: first to last).
        
    Raises:
        ValueError: If config format is critically invalid (in strict mode or for unrecoverable errors).
        FileNotFoundError: If config file doesn't exist.
    """
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    rules = []
    seen_masks = Counter()  # Track duplicate masks for warnings
    line_number = 0
    error_lines = []  # Track lines with errors for strict mode
    
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line_number += 1
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            
            # Warn if line has more than two ':' which may indicate ambiguous fields
            # (e.g., categories containing ':' are not currently supported)
            if line.count(':') > 2:
                logger.warning(
                    f"Line {line_number}: Ambiguous ':' fields; categories containing ':' "
                    f"are not supported. Parsing may be incorrect: {line}"
                )

            # Parse line: mask:category:goal_in_day
            # Use rsplit to split from the right, since mask can contain colons (e.g., re:pattern)
            parts = line.rsplit(':', 2)
            if len(parts) != 3:
                error_msg = (
                    f"Line {line_number}: Invalid format (expected 3 fields separated by ':'). "
                    f"Line: {line}"
                )
                if strict:
                    error_lines.append(error_msg)
                else:
                    logger.warning(error_msg + " Skipping.")
                continue
            
            mask, category, goal_str = parts
            mask = mask.strip()
            category = category.strip()
            goal_str = goal_str.strip()
            
            # Validate fields
            if not mask:
                error_msg = f"Line {line_number}: Empty mask. Line: {line}"
                if strict:
                    error_lines.append(error_msg)
                else:
                    logger.warning(error_msg + " Skipping.")
                continue
            
            if not category:
                error_msg = f"Line {line_number}: Empty category. Line: {line}"
                if strict:
                    error_lines.append(error_msg)
                else:
                    logger.warning(error_msg + " Skipping.")
                continue
            
            # Parse goal_in_day (supports comma and dot as decimal separator)
            try:
                goal_normalized = goal_str.replace(',', '.')
                goal_per_day = Decimal(goal_normalized)
                if goal_per_day < 0:
                    logger.warning(
                        f"Line {line_number}: Negative goal ({goal_per_day}). "
                        f"Using absolute value."
                    )
                    goal_per_day = abs(goal_per_day)
            except (InvalidOperation, ValueError) as e:
                error_msg = (
                    f"Line {line_number}: Invalid goal value '{goal_str}' ({e}). "
                    f"Line: {line}"
                )
                if strict:
                    error_lines.append(error_msg)
                else:
                    logger.warning(error_msg + " Skipping.")
                continue
            
            # Detect if mask is regex (starts with 're:')
            is_regex = False
            # Detect 're' prefix with optional whitespace before ':' and after it: e.g., 're:pattern', 're : pattern'
            re_prefix_match = re.match(r'^re\s*:(.*)$', mask, flags=re.IGNORECASE)
            if re_prefix_match:
                is_regex = True
                mask = re_prefix_match.group(1).lstrip()
                # Validate regex syntax
                try:
                    re.compile(mask)
                except re.error as e:
                    error_msg = (
                        f"Line {line_number}: Invalid regex '{mask}' ({e}). "
                        f"Line: {line}"
                    )
                    if strict:
                        error_lines.append(error_msg)
                    else:
                        logger.warning(error_msg + " Skipping.")
                    continue
            
            # Track duplicate masks
            seen_masks[mask] += 1
            if seen_masks[mask] > 1:
                logger.warning(
                    f"Line {line_number}: Duplicate mask '{mask}' "
                    f"(category: {category}). First match will take priority."
                )
            
            rule = CategoryRule(
                mask=mask,
                category=category,
                goal_per_day=goal_per_day,
                is_regex=is_regex
            )
            rules.append(rule)
    
    # In strict mode, fail if any errors occurred
    if strict and error_lines:
        error_summary = "\n".join(error_lines)
        raise ValueError(f"Config file has critical errors:\n{error_summary}")
    
    if not rules:
        logger.warning(f"No valid rules found in {config_path}")
    
    return rules


def categorize_transaction(
    transaction: Transaction,
    rules: List[CategoryRule],
    *,
    case_insensitive: bool = False,
) -> str:
    """Assign category to a transaction based on rules.
    
    Args:
        transaction: Transaction object with 'purpose' field.
        rules: List of category rules (ordered by priority).
        
    Returns:
        Category name, or 'Other' if no rule matches.
    """
    purpose = transaction.purpose
    
    # First matching rule wins (priority order)
    for rule in rules:
        if _matches_rule(purpose, rule, case_insensitive=case_insensitive):
            return rule.category
    
    return "Other"


def _matches_rule(
    purpose: str,
    rule: CategoryRule,
    *,
    case_insensitive: bool = False,
) -> bool:
    """Check if purpose matches the rule's mask.
    
    Args:
        purpose: Transaction purpose/description.
        rule: CategoryRule to match against.
        
    Returns:
        True if purpose matches the rule's mask.
    """
    if rule.is_regex:
        # Regex matching
        try:
            flags = re.IGNORECASE if case_insensitive else 0
            return bool(re.search(rule.mask, purpose, flags=flags))
        except re.error:
            # Shouldn't happen (validated during load), but be safe
            return False
    else:
        # Glob or substring matching
        # Check if mask contains glob characters (*, ?)
        if '*' in rule.mask or '?' in rule.mask:
            # Use fnmatch for glob patterns
            if case_insensitive:
                return fnmatch.fnmatch(purpose.lower(), rule.mask.lower())
            return fnmatch.fnmatch(purpose, rule.mask)
        else:
            # Simple substring matching (case-sensitive)
            if case_insensitive:
                return rule.mask.lower() in purpose.lower()
            return rule.mask in purpose


def get_uncategorized_purposes(
    transactions: List[Transaction],
    rules: List[CategoryRule],
    top_n: int = 10,
    *,
    amount_source: Literal['operation', 'account', 'auto'] = 'auto',
    case_insensitive: bool = False,
) -> List[tuple[str, Decimal]]:
    """Get top-N uncategorized purposes by total expense.
    
    Args:
        transactions: List of transactions.
        rules: List of category rules.
        top_n: Number of top purposes to return.
        
    Returns:
        List of (purpose, total_expense) tuples, sorted by expense descending.
    """
    # Aggregate expenses by purpose for uncategorized transactions
    purpose_totals = {}
    
    for txn in transactions:
        category = categorize_transaction(txn, rules, case_insensitive=case_insensitive)
        if category == "Other":
            # Get expense amount (handle both operation and account currencies)
            if amount_source == 'operation':
                expense = txn.expense_amount_operation or Decimal(0)
            elif amount_source == 'account':
                expense = txn.expense_amount_account or Decimal(0)
            else:  # 'auto' (backward-compatible behavior)
                expense = txn.expense_amount_operation or txn.expense_amount_account or Decimal(0)
            if expense > 0:  # Only count actual expenses
                purpose_totals[txn.purpose] = purpose_totals.get(txn.purpose, Decimal(0)) + expense
    
    # Sort by total expense descending and return top-N
    sorted_purposes = sorted(
        purpose_totals.items(),
        key=lambda x: x[1],
        reverse=True
    )
    return sorted_purposes[:top_n]

