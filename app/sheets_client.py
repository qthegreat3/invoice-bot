"""Google Sheets client for reading/writing billing data."""

from typing import Sequence

from .models import CustomerConfig

REQUIRED_COLUMNS = [
    "Customer Name",
    "Billing Type",
    "Rate",
    "Active",
    "Platform Fee Month",
    "Totango Account ID",
    "Orderly Customer ID",
    "Notes",
]


def parse_customer_rows(rows: Sequence[dict[str, str]]) -> list[CustomerConfig]:
    """
    Given a sequence of row dicts (column name -> string value),
    parse and return a list of CustomerConfig objects.

    Parsing rules:
    - Whitespace around values is stripped.
    - Active: "yes" (case-insensitive) -> True, anything else -> False.
    - Rate: converted to float; raises ValueError on invalid values.
    - Empty strings for optional fields (Platform Fee Month, Totango Account ID,
      Orderly Customer ID, Notes) -> None.
    - Billing Type is stored as-is after stripping whitespace.

    Args:
        rows: Sequence of dictionaries mapping column names to string values.

    Returns:
        List of CustomerConfig objects parsed from the rows.

    Raises:
        ValueError: If Rate cannot be converted to float.
    """
    configs = []
    
    for row in rows:
        # Strip whitespace from all values
        name = row.get("Customer Name", "").strip()
        billing_type = row.get("Billing Type", "").strip()
        rate_str = row.get("Rate", "").strip()
        active_str = row.get("Active", "").strip()
        platform_fee_month = row.get("Platform Fee Month", "").strip()
        totango_account_id = row.get("Totango Account ID", "").strip()
        orderly_customer_id = row.get("Orderly Customer ID", "").strip()
        notes = row.get("Notes", "").strip()
        
        # Parse Active: "yes" (case-insensitive) -> True, else False
        active = active_str.lower() == "yes"
        
        # Parse Rate: convert to float, raise ValueError on invalid
        try:
            rate = float(rate_str)
        except (ValueError, TypeError) as e:
            raise ValueError(f"Rate must be a valid number, got: {rate_str!r}") from e
        
        # Convert empty strings to None for optional fields
        platform_fee_month = platform_fee_month if platform_fee_month else None
        totango_account_id = totango_account_id if totango_account_id else None
        orderly_customer_id = orderly_customer_id if orderly_customer_id else None
        notes = notes if notes else None
        
        config = CustomerConfig(
            name=name,
            billing_type=billing_type,
            rate=rate,
            active=active,
            platform_fee_month=platform_fee_month,
            totango_account_id=totango_account_id,
            orderly_customer_id=orderly_customer_id,
            notes=notes,
        )
        configs.append(config)
    
    return configs


class SheetsClient:
    """
    Abstraction for loading billing configuration from a spreadsheet-like source.
    
    For v0.1, we will add a simple in-memory implementation for tests.
    In a later step, we will add a real Google Sheets-backed implementation.
    """

    def __init__(self, rows: Sequence[dict[str, str]] | None = None) -> None:
        """
        Initialize the SheetsClient.
        
        If rows is provided, it is used as the backing store (for tests).
        In the future, we will allow rows to be None and instead pull from Google Sheets.
        
        Args:
            rows: Optional sequence of row dictionaries. If None, Google Sheets
                  integration will be required (not yet implemented).
        """
        self._rows = list(rows) if rows is not None else None

    def load_customers(self) -> list[CustomerConfig]:
        """
        Load customer configs from the backing rows using parse_customer_rows.
        
        Returns:
            List of CustomerConfig objects parsed from the rows.
            
        Raises:
            NotImplementedError: If no rows were provided (Google Sheets integration
                                 not yet implemented).
        """
        if self._rows is None:
            raise NotImplementedError(
                "Google Sheets integration not yet implemented. "
                "Provide rows parameter for in-memory testing."
            )
        
        return parse_customer_rows(self._rows)
