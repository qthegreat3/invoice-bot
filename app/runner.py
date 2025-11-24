"""Main application runner and orchestration."""

import logging
from calendar import monthrange
from datetime import date
from typing import Sequence, Tuple

from .billing_engine import get_previous_month, compute_line_item
from .models import BillingLineItem, CustomerConfig, DailyUsageRow, ExportEvent
from .sheets_client import SheetsClient
from .totango_client import FakeTotangoUsageClient
from .ui_usage_client import FakeUiUsageClient
from .proofs import write_totango_usage_csv, write_ui_exports_csv, DEFAULT_PROOFS_DIR
from .gmail_client import build_billing_draft
from .slack_client import build_billing_summary_message

logger = logging.getLogger(__name__)


def run_billing_once(
    today: date,
    sheet_client: SheetsClient,
    totango_client: FakeTotangoUsageClient,
    ui_client: FakeUiUsageClient,
    proofs_base_dir: str | None = None,
) -> Tuple[Sequence[BillingLineItem], Sequence[Tuple[str, str]], str, str]:
    """
    Orchestrate a single billing run using stubbed clients.

    Args:
        today: The reference date (used to compute previous month)
        sheet_client: SheetsClient for loading customer configs
        totango_client: FakeTotangoUsageClient for API usage data
        ui_client: FakeUiUsageClient for UI export data
        proofs_base_dir: Optional base directory for proof CSVs (defaults to DEFAULT_PROOFS_DIR)

    Returns:
        - line_items: successfully computed BillingLineItems
        - errors: list of (customer_name, error_message)
        - draft_subject: subject of the Gmail draft
        - slack_message: the Slack summary text
    """
    # Compute previous month/year from today
    month, year = get_previous_month(today)
    
    # Compute date range for the previous month
    _, last_day = monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, last_day)
    
    # Load customers via sheet_client.load_customers()
    all_customers = sheet_client.load_customers()
    
    # Filter to active customers
    active_customers = [c for c in all_customers if c.active]
    
    line_items = []
    errors = []
    
    # Import Path here to avoid circular imports
    from pathlib import Path
    
    # Use provided proofs_base_dir or default
    if proofs_base_dir is not None:
        base_dir = Path(proofs_base_dir)
    else:
        base_dir = DEFAULT_PROOFS_DIR
    
    # For each customer
    for customer in active_customers:
        try:
            # Initialize usage counts and proof links
            api_usage_count = 0
            ui_usage_count = 0
            proof_links = []
            
            # If "API" in billing_type
            if "API" in customer.billing_type:
                if customer.totango_account_id is None:
                    logger.warning(
                        f"Customer {customer.name} has API billing type but no Totango Account ID"
                    )
                else:
                    # Fetch daily usage via totango_client.get_daily_usage
                    daily_usage = totango_client.get_daily_usage(
                        account_id=customer.totango_account_id,
                        start_date=start_date,
                        end_date=end_date,
                    )
                    
                    # Sum to api_usage_count
                    api_usage_count = sum(row.count for row in daily_usage)
                    
                    # Generate a proof CSV via write_totango_usage_csv and append path to proof_links
                    proof_path = write_totango_usage_csv(
                        customer=customer,
                        month=month,
                        year=year,
                        daily_usage=daily_usage,
                        base_dir=base_dir,
                    )
                    proof_links.append(proof_path)
            
            # If "UI" in billing_type
            if "UI" in customer.billing_type:
                if customer.orderly_customer_id is None:
                    logger.warning(
                        f"Customer {customer.name} has UI billing type but no Orderly Customer ID"
                    )
                else:
                    # Fetch exports via ui_client.get_exports
                    exports = ui_client.get_exports(
                        customer_id=customer.orderly_customer_id,
                        start_date=start_date,
                        end_date=end_date,
                    )
                    
                    # Sum npi_count to ui_usage_count
                    ui_usage_count = sum(event.npi_count for event in exports)
                    
                    # Generate a proof CSV via write_ui_exports_csv and append path
                    proof_path = write_ui_exports_csv(
                        customer=customer,
                        month=month,
                        year=year,
                        exports=exports,
                        base_dir=base_dir,
                    )
                    proof_links.append(proof_path)
            
            # Compute BillingLineItem via compute_line_item
            line_item = compute_line_item(
                config=customer,
                month=month,
                year=year,
                api_usage_count=api_usage_count,
                ui_usage_count=ui_usage_count,
                proof_links=proof_links,
            )
            
            # Append to line_items
            line_items.append(line_item)
            
        except Exception as e:
            # On any per-customer exception, log error and add to errors instead of raising
            error_msg = str(e)
            logger.error(f"Error processing customer {customer.name}: {error_msg}", exc_info=True)
            errors.append((customer.name, error_msg))
    
    # After loop: Build a GmailDraft via build_billing_draft
    draft = build_billing_draft(
        month=month,
        year=year,
        line_items=line_items,
    )
    
    # Build a Slack message via build_billing_summary_message
    slack_message = build_billing_summary_message(
        month=month,
        year=year,
        line_items=line_items,
        errors=errors,
        draft_subject=draft.subject,
    )
    
    # Return (line_items, errors, draft.subject, slack_message)
    return (line_items, errors, draft.subject, slack_message)
