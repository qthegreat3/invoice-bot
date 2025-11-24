"""Totango API client for fetching customer usage data."""

from datetime import date
from typing import Iterable, Protocol

from .models import DailyUsageRow


class TotangoUsageClient(Protocol):
    """
    Protocol for fetching daily API usage for a given Totango account.
    """

    def get_daily_usage(
        self,
        account_id: str,
        start_date: date,
        end_date: date,
    ) -> Iterable[DailyUsageRow]:
        """
        Fetch daily usage data for a Totango account within a date range.
        
        Args:
            account_id: The Totango account ID
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            Iterable of DailyUsageRow objects for dates within the range
        """
        ...


class FakeTotangoUsageClient:
    """
    Fake implementation of TotangoUsageClient for testing.
    
    Uses an in-memory dictionary to store usage data by account ID.
    """

    def __init__(self, usage_map: dict[str, list[DailyUsageRow]]) -> None:
        """
        Initialize the fake client with usage data.
        
        Args:
            usage_map: Dictionary mapping account IDs to lists of DailyUsageRow objects
        """
        self._usage_map = usage_map

    def get_daily_usage(
        self,
        account_id: str,
        start_date: date,
        end_date: date,
    ) -> Iterable[DailyUsageRow]:
        """
        Return only rows within the requested date range.
        
        Args:
            account_id: The Totango account ID
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            List of DailyUsageRow objects filtered by date range
        """
        rows = self._usage_map.get(account_id, [])
        return [
            r for r in rows
            if start_date <= r.date <= end_date
        ]
