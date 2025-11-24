"""Slack client for notifications and interactions."""

from datetime import date
from typing import Sequence

from .models import BillingLineItem


def build_billing_summary_message(
    month: int,
    year: int,
    line_items: Sequence[BillingLineItem],
    errors: Sequence[tuple[str, str]],  # (customer_name, error_message)
    draft_subject: str,
) -> str:
    """
    Build a plaintext Slack message summarizing billing results.

    Format example:

    Billing Bot – Draft Invoicing for May 2025

    Acme Health: $12,345.00 (API, 49,380 calls @ $0.25) [proof]
    BrightCare: $0.00 (UI, 0 NPIs exported @ $0.25) [proof]
    Sunrise Payers: $2,400.00 (platform fee only) [proof]

    Errors:
    XYZ Health: failed to fetch Totango usage – see logs.

    Draft email ready in your Gmail: "Orderly Invoicing for May 2025"

    Args:
        month: Billing month (1-12)
        year: Billing year
        line_items: Sequence of BillingLineItem objects
        errors: Sequence of (customer_name, error_message) tuples
        draft_subject: Subject of the draft email

    Returns:
        Formatted Slack message string
    """
    # Compute month name
    month_name = date(year, month, 1).strftime("%B")
    
    # Build message lines
    lines = []
    
    # Header
    lines.append(f"Billing Bot – Draft Invoicing for {month_name} {year}")
    lines.append("")
    
    # Customer line items
    for item in line_items:
        # Start with customer name and total
        line = f"{item.name}: ${item.total:,.2f}"
        
        # Add billing type and usage summary
        if item.platform_fee > 0 and item.usage_amount == 0:
            # Platform fee only
            line += " (platform fee only)"
        elif item.billing_type == "API":
            # API-only
            line += f" (API, {item.api_usage_count:,} calls @ ${item.rate:.2f})"
        elif item.billing_type == "UI":
            # UI-only
            line += f" (UI, {item.ui_usage_count:,} NPIs exported @ ${item.rate:.2f})"
        elif item.billing_type == "API & UI":
            # Both API and UI
            total_units = item.api_usage_count + item.ui_usage_count
            line += f" (API & UI, {item.api_usage_count:,} calls + {item.ui_usage_count:,} exports, {total_units:,} units @ ${item.rate:.2f})"
        
        # Add [proof] tag if proof links exist
        if item.proof_links:
            line += " [proof]"
        
        lines.append(line)
    
    # Errors section
    if errors:
        lines.append("")
        lines.append("Errors:")
        for customer_name, error_message in errors:
            lines.append(f"{customer_name}: {error_message}")
    
    # Draft email reference
    lines.append("")
    lines.append(f'Draft email ready in your Gmail: "{draft_subject}"')
    
    return "\n".join(lines)
