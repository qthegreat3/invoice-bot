"""Gmail client for sending invoices via email."""

from datetime import date
from typing import Sequence

from .models import BillingLineItem


class GmailDraft:
    """Represents a Gmail draft with subject and body."""

    def __init__(self, subject: str, body: str):
        """
        Initialize a Gmail draft.
        
        Args:
            subject: Email subject line
            body: Email body text
        """
        self.subject = subject
        self.body = body


def build_billing_draft(
    month: int,
    year: int,
    line_items: Sequence[BillingLineItem],
) -> GmailDraft:
    """
    Build the subject and plaintext body for the AP invoicing email.

    Subject example: "Orderly Invoicing for May 2025"

    Body structure (plaintext):
    - Greeting line
    - A line indicating the billing month
    - A bullet for each customer with:
      - name, total, type, usage counts/rate, platform fee if any
      - proof links (one per line or comma-separated)
    - Closing with Quintin's name

    Args:
        month: Billing month (1-12)
        year: Billing year
        line_items: Sequence of BillingLineItem objects

    Returns:
        GmailDraft with subject and body
    """
    # Compute month name
    month_name = date(year, month, 1).strftime("%B")
    
    # Build subject
    subject = f"Orderly Invoicing for {month_name} {year}"
    
    # Build body
    body_lines = []
    
    # Greeting
    body_lines.append("Hello,")
    body_lines.append("")
    
    # Billing month indication
    body_lines.append(f"Please find below the invoicing details for {month_name} {year}:")
    body_lines.append("")
    
    # Customer line items
    for item in line_items:
        # Customer name and total
        body_lines.append(f"• {item.name}: ${item.total:.2f}")
        
        # Billing type and usage details
        if item.billing_type == "API":
            body_lines.append(f"  Type: API")
            body_lines.append(f"  API Usage: {item.api_usage_count:,} calls @ ${item.rate:.2f}/call = ${item.usage_amount:.2f}")
        elif item.billing_type == "UI":
            body_lines.append(f"  Type: UI")
            body_lines.append(f"  UI Usage: {item.ui_usage_count:,} exports @ ${item.rate:.2f}/export = ${item.usage_amount:.2f}")
        elif item.billing_type == "API & UI":
            body_lines.append(f"  Type: API & UI")
            body_lines.append(f"  API Usage: {item.api_usage_count:,} calls")
            body_lines.append(f"  UI Usage: {item.ui_usage_count:,} exports")
            body_lines.append(f"  Combined Usage: {item.api_usage_count + item.ui_usage_count:,} units @ ${item.rate:.2f}/unit = ${item.usage_amount:.2f}")
        
        # Platform fee if present
        if item.platform_fee > 0:
            body_lines.append(f"  Platform Fee: ${item.platform_fee:.2f}")
        
        # Proof links
        if item.proof_links:
            body_lines.append(f"  Proof Links:")
            for link in item.proof_links:
                body_lines.append(f"    - {link}")
        
        # Notes if present
        if item.notes:
            body_lines.append(f"  Notes: {item.notes}")
        
        body_lines.append("")
    
    # Closing
    body_lines.append("Best regards,")
    body_lines.append("Quintin")
    
    body = "\n".join(body_lines)
    
    return GmailDraft(subject=subject, body=body)
