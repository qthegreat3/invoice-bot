"""Core billing engine logic."""

from datetime import date


def get_previous_month(today: date) -> tuple[int, int]:
    """
    Compute the previous calendar month from a given date.
    
    Args:
        today: The reference date
        
    Returns:
        A tuple of (month, year) for the previous calendar month.
        Example: if today is 2025-01-15, returns (12, 2024).
    """
    if today.month == 1:
        # January -> December of previous year
        return (12, today.year - 1)
    else:
        # Any other month -> previous month of same year
        return (today.month - 1, today.year)
