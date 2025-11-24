"""Google Sheets client for reading/writing billing data."""

import os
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
    
    Supports two modes:
    - In-memory mode: Provide `rows` parameter for testing
    - Google Sheets mode: Provide `spreadsheet_id` to fetch from Google Sheets
    """

    def __init__(
        self,
        rows: Sequence[dict[str, str]] | None = None,
        spreadsheet_id: str | None = None,
        worksheet_name: str = "customers",
    ) -> None:
        """
        Initialize the SheetsClient.
        
        Args:
            rows: Optional sequence of row dictionaries. If provided, uses in-memory mode.
            spreadsheet_id: Optional Google Sheets spreadsheet ID. If provided and rows is None,
                          uses Google Sheets mode.
            worksheet_name: Name of the worksheet to read from (default: "customers").
                           Only used when spreadsheet_id is provided.
        """
        self._rows = list(rows) if rows is not None else None
        self._spreadsheet_id = spreadsheet_id
        self._worksheet_name = worksheet_name

    def load_customers(self) -> list[CustomerConfig]:
        """
        Load customer configs from the backing data source.
        
        Returns:
            List of CustomerConfig objects parsed from the data.
            
        Raises:
            ValueError: If neither rows nor spreadsheet_id is provided.
        """
        # If in-memory mode (rows provided), use those
        if self._rows is not None:
            return parse_customer_rows(self._rows)
        
        # If Google Sheets mode (spreadsheet_id provided), fetch from Google Sheets
        if self._spreadsheet_id is not None:
            rows = self._load_rows_from_google_sheets()
            return parse_customer_rows(rows)
        
        # Neither mode specified
        raise ValueError(
            "Either 'rows' (for in-memory mode) or 'spreadsheet_id' (for Google Sheets mode) "
            "must be provided."
        )

    def _load_rows_from_google_sheets(self) -> list[dict[str, str]]:
        """
        Load raw row data from Google Sheets using the Google Sheets API.
        
        This method:
        1. Builds a Google Sheets API service client
        2. Fetches values from the specified worksheet
        3. Converts the 2D array (header + rows) into a list of dicts
        
        Returns:
            List of dictionaries mapping column names to string values.
            
        Raises:
            ImportError: If google-api-python-client is not installed.
            Exception: If Google Sheets API call fails (e.g., authentication, network).
        """
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build
        except ImportError as e:
            raise ImportError(
                "google-api-python-client is required for Google Sheets integration. "
                "Install it with: pip install google-api-python-client"
            ) from e
        
        # Build the service
        # Credentials should be provided via environment variable or service account file
        # For now, we'll use a placeholder that can be configured later
        credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        if credentials_path:
            credentials = service_account.Credentials.from_service_account_file(
                credentials_path,
                scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"],
            )
        else:
            # Try to use default credentials (e.g., from gcloud auth application-default login)
            # This will raise an error if not configured, which is fine for now
            from google.auth import default
            credentials, _ = default(
                scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"]
            )
        
        service = build("sheets", "v4", credentials=credentials)
        
        # Fetch values from the worksheet
        # The range format is: "worksheet_name!A:Z" or just "worksheet_name" for all data
        range_name = f"{self._worksheet_name}!A:Z"
        
        try:
            result = (
                service.spreadsheets()
                .values()
                .get(spreadsheetId=self._spreadsheet_id, range=range_name)
                .execute()
            )
            values = result.get("values", [])
        except Exception as e:
            raise RuntimeError(
                f"Failed to fetch data from Google Sheets (spreadsheet_id={self._spreadsheet_id}, "
                f"worksheet={self._worksheet_name}): {e}"
            ) from e
        
        if not values:
            return []
        
        # First row is the header
        if len(values) < 1:
            return []
        
        header = [str(cell).strip() for cell in values[0]]
        
        # Convert remaining rows to dicts
        rows = []
        for row_values in values[1:]:
            # Pad row to match header length if needed
            padded_row = row_values + [""] * (len(header) - len(row_values))
            row_dict = {header[i]: str(padded_row[i]) for i in range(len(header))}
            rows.append(row_dict)
        
        return rows
