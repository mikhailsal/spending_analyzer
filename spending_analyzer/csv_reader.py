"""CSV reading and validation for bank statements.

Stage 2: Implement CSV reading with `;`, UTF-8 (BOM) support, Cyrillic column names.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import List, Dict


# Required columns as they appear in the CSV header (11 columns)
REQUIRED_COLUMNS = [
    "Дата операции",
    "Выполнено банком",
    "Номер документа",
    "Сумма в валюте операции (поступления)",
    "Сумма в валюте операции (расходы)",
    "Валюта операции",
    "Сумма в валюте счета (поступления)",
    "Сумма в валюте счета (расходы)",
    "Валюта счета",
    "Детали операции (назначение платежа)",
    "Номер карты",
]


def read_csv(file_path: str) -> List[Dict[str, str]]:
    """Read and validate CSV bank statement.
    
    Args:
        file_path: Path to the CSV file.
        
    Returns:
        List of raw transaction dictionaries (values left as strings).
        
    Raises:
        ValueError: If required columns are missing.
        FileNotFoundError: If the file does not exist.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    # utf-8-sig handles BOM if present
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        # Validate header
        if reader.fieldnames is None:
            raise ValueError("CSV appears to have no header row")

        header = [name.strip() if isinstance(name, str) else name for name in reader.fieldnames]
        missing = [col for col in REQUIRED_COLUMNS if col not in header]
        if missing:
            raise ValueError(
                "CSV missing required columns: " + ", ".join(missing)
            )

        rows: List[Dict[str, str]] = []
        for raw in reader:
            if raw is None:
                continue
            # Leave values as-is (strings); trim outer whitespace without touching internal spaces
            normalized: Dict[str, str] = {}
            for key, value in raw.items():
                k = key.strip() if isinstance(key, str) else key
                v = value.strip() if isinstance(value, str) else value
                normalized[k] = v
            # Skip fully empty lines
            if all((v == "" or v is None) for v in normalized.values()):
                continue
            rows.append(normalized)

        return rows


def head(file_path: str, n: int) -> List[Dict[str, str]]:
    """Return the first N transaction rows from a CSV (after validation)."""
    if n <= 0:
        return []
    rows = read_csv(file_path)
    return rows[:n]


def is_negative_amount(amount_str: str) -> bool:
    """Detect whether a string amount represents a negative value.
    
    This does not parse the amount; it checks leading minus sign after trimming spaces.
    Parsing to numbers is implemented in Stage 3.
    """
    if not isinstance(amount_str, str):
        return False
    s = amount_str.strip()
    return s.startswith("-") and any(ch.isdigit() for ch in s)


def is_refund_expense(row: Dict[str, str]) -> bool:
    """Return True if the expense amount in operation currency is negative (refund).
    
    The negative sign indicates a refund that should reduce expense totals in later stages.
    """
    key = "Сумма в валюте операции (расходы)"
    value = row.get(key, "")
    return is_negative_amount(value)

