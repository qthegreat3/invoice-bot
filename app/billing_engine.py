"""Core billing engine logic."""

from datetime import date

from .models import CustomerConfig, BillingLineItem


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


def compute_line_item(
    config: CustomerConfig,
    month: int,
    year: int,
    api_usage_count: int,
    ui_usage_count: int,
    proof_links: list[str] | None = None,
) -> BillingLineItem:
    """
    Compute a billing line item for a customer based on usage and configuration.
    
    Business rules:
    - Usage amount = (api_usage_count + ui_usage_count) * rate
    - Platform fee is 2400.0 if platform_fee_month matches the billing month, else 0.0
    - Total = usage_amount + platform_fee
    
    Args:
        config: Customer configuration
        month: Billing month (1-12)
        year: Billing year
        api_usage_count: Number of API usage units
        ui_usage_count: Number of UI usage units
        proof_links: Optional list of proof links (defaults to empty list)
        
    Returns:
        A BillingLineItem with computed values
    """
    # Compute the month name for comparison
    billing_month_name = date(year, month, 1).strftime("%B")
    
    # Determine platform fee: 2400.0 if platform_fee_month matches, else 0.0
    if config.platform_fee_month == billing_month_name:
        platform_fee = 2400.0
    else:
        platform_fee = 0.0
    
    # Compute usage amount: total units * rate
    total_usage = api_usage_count + ui_usage_count
    usage_amount = total_usage * config.rate
    
    # Compute total: usage + platform fee
    total = usage_amount + platform_fee
    
    # Handle None proof_links as empty list
    if proof_links is None:
        proof_links = []
    
    return BillingLineItem(
        name=config.name,
        billing_type=config.billing_type,
        rate=config.rate,
        api_usage_count=api_usage_count,
        ui_usage_count=ui_usage_count,
        usage_amount=usage_amount,
        platform_fee=platform_fee,
        total=total,
        proof_links=proof_links,
        notes=config.notes,
    )
