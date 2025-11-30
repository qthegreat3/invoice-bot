"""Gmail client for sending invoices via email."""

import logging
import os
from datetime import date
from email.mime.text import MIMEText
from typing import Sequence

from .models import BillingLineItem

logger = logging.getLogger(__name__)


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


def create_draft_via_gmail_api(
    user_email: str,
    month: int,
    year: int,
    line_items: Sequence[BillingLineItem],
) -> str:
    """
    Use Gmail API to create a draft email for the given user_email,
    using build_billing_draft() for subject/body.

    Args:
        user_email: Email address of the user to create the draft for
        month: Billing month (1-12)
        year: Billing year
        line_items: Sequence of BillingLineItem objects

    Returns:
        The draft ID from Gmail API

    Raises:
        ImportError: If google-api-python-client is not installed
        Exception: If Gmail API call fails (e.g., authentication, network)
    """
    # Build a GmailDraft via build_billing_draft
    draft = build_billing_draft(
        month=month,
        year=year,
        line_items=line_items,
    )

    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError as e:
        raise ImportError(
            "google-api-python-client is required for Gmail integration. "
            "Install it with: pip install google-api-python-client"
        ) from e

    # Build the Gmail service
    # Credentials should be provided via environment variable or service account file
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if credentials_path:
        from google.oauth2.credentials import Credentials
        # For Gmail API, we typically use OAuth2 user credentials, not service account
        # This is a placeholder - in production, you'd use OAuth2 flow
        # For now, try service account if provided, otherwise default credentials
        try:
            credentials = service_account.Credentials.from_service_account_file(
                credentials_path,
                scopes=["https://www.googleapis.com/auth/gmail.compose"],
            )
        except Exception:
            # If service account doesn't work, try default credentials
            from google.auth import default
            credentials, _ = default(
                scopes=["https://www.googleapis.com/auth/gmail.compose"]
            )
    else:
        # Try to use default credentials (e.g., from gcloud auth application-default login)
        from google.auth import default
        credentials, _ = default(
            scopes=["https://www.googleapis.com/auth/gmail.compose"]
        )

    service = build("gmail", "v1", credentials=credentials)

    # Construct a MIME message with the subject/body
    message = MIMEText(draft.body)
    message["To"] = user_email
    message["From"] = user_email  # Drafts are typically from the authenticated user
    message["Subject"] = draft.subject

    # Encode the message in base64url format (required by Gmail API)
    import base64

    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    # Create the draft via Gmail API
    try:
        draft_obj = {
            "message": {
                "raw": raw_message,
            }
        }
        result = (
            service.users()
            .drafts()
            .create(userId="me", body=draft_obj)
            .execute()
        )
        draft_id = result["id"]
        logger.info(f"Created Gmail draft with ID: {draft_id} for {user_email}")
        return draft_id
    except Exception as e:
        logger.error(f"Failed to create Gmail draft: {e}", exc_info=True)
        raise RuntimeError(f"Failed to create Gmail draft: {e}") from e
