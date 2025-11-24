"""UI usage tracking client."""

from datetime import date
from typing import Iterable, Protocol

from .models import ExportEvent


class UiUsageClient(Protocol):
    """
    Protocol for fetching export events (UI usage) for a given customer.
    """

    def get_exports(
        self,
        customer_id: str,
        start_date: date,
        end_date: date,
    ) -> Iterable[ExportEvent]:
        """
        Fetch export events (UI usage) for a customer within a date range.
        
        Args:
            customer_id: The customer ID
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            Iterable of ExportEvent objects for dates within the range
        """
        ...


class FakeUiUsageClient:
    """
    Fake implementation of UiUsageClient for testing.
    
    Uses an in-memory dictionary to store export events by customer ID.
    """

    def __init__(self, exports_map: dict[str, list[ExportEvent]]) -> None:
        """
        Initialize the fake client with export event data.
        
        Args:
            exports_map: Dictionary mapping customer IDs to lists of ExportEvent objects
        """
        self._exports_map = exports_map

    def get_exports(
        self,
        customer_id: str,
        start_date: date,
        end_date: date,
    ) -> Iterable[ExportEvent]:
        """
        Return only events within the requested date range.
        
        Args:
            customer_id: The customer ID
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            List of ExportEvent objects filtered by date range
        """
        events = self._exports_map.get(customer_id, [])
        return [
            e for e in events
            if start_date <= e.date <= end_date
        ]
