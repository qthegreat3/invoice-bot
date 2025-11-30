"""Main application runner and orchestration."""

import logging
import os
from calendar import monthrange
from datetime import date
from typing import Sequence, Tuple

from .billing_engine import get_previous_month, compute_line_item
from .models import BillingLineItem
from .sheets_client import SheetsClient
from .totango_client import BigQueryUsageClient, FakeTotangoUsageClient, TotangoUsageClient
from .ui_usage_client import FakeUiUsageClient
from .proofs import write_totango_usage_csv, write_ui_exports_csv, DEFAULT_PROOFS_DIR
from .gmail_client import build_billing_draft, create_draft_via_gmail_api
from .slack_client import build_billing_summary_message, post_billing_summary_to_slack

logger = logging.getLogger(__name__)


def run_billing_once(
    today: date,
    sheet_client: SheetsClient,
    totango_client: TotangoUsageClient,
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
                # Use customer name to match against BigQuery customer_name
                # The totango_account_id field can be used as an override if provided,
                # otherwise use customer.name
                customer_identifier = customer.totango_account_id or customer.name
                
                # Fetch daily usage via totango_client.get_daily_usage
                daily_usage = totango_client.get_daily_usage(
                    account_id=customer_identifier,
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


def run_billing_production(today: date) -> None:
    """
    Production entrypoint:

    - Reads environment variables:
      - SHEETS_SPREADSHEET_ID
      - SHEETS_WORKSHEET_NAME (optional, defaults to "customers")
      - GMAIL_USER_EMAIL
      - SLACK_BOT_TOKEN
      - SLACK_USER_ID
    - Constructs:
      - SheetsClient in Google mode
      - Real Totango and UI usage clients (can be placeholders for now)
    - Calls run_billing_once(...)
    - Uses create_draft_via_gmail_api() to create the draft.
    - Uses post_billing_summary_to_slack() to send the summary.

    Args:
        today: The reference date (used to compute previous month)

    Raises:
        ValueError: If required environment variables are missing
        Exception: If any step fails (network, API, etc.)
    """
    # Read environment variables
    sheets_spreadsheet_id = os.getenv("SHEETS_SPREADSHEET_ID")
    sheets_worksheet_name = os.getenv("SHEETS_WORKSHEET_NAME", "customers")
    gmail_user_email = os.getenv("GMAIL_USER_EMAIL")
    slack_bot_token = os.getenv("SLACK_BOT_TOKEN")
    slack_user_id = os.getenv("SLACK_USER_ID")

    # Validate required environment variables
    if not sheets_spreadsheet_id:
        raise ValueError("SHEETS_SPREADSHEET_ID environment variable is required")
    if not gmail_user_email:
        raise ValueError("GMAIL_USER_EMAIL environment variable is required")
    if not slack_bot_token:
        raise ValueError("SLACK_BOT_TOKEN environment variable is required")
    if not slack_user_id:
        raise ValueError("SLACK_USER_ID environment variable is required")

    logger.info(f"Starting production billing run for {today}")

    # Construct SheetsClient in Google mode
    sheet_client = SheetsClient(
        rows=None,
        spreadsheet_id=sheets_spreadsheet_id,
        worksheet_name=sheets_worksheet_name,
    )

    # Construct BigQueryUsageClient to query BigQuery for usage data
    gcp_project = os.getenv("GCP_PROJECT")
    bigquery_dataset_id = os.getenv("BIGQUERY_DATASET_ID", "default")
    bigquery_table_id = os.getenv("BIGQUERY_TABLE_ID", "totango_logged_opd_api_usage")
    
    if not gcp_project:
        raise ValueError("GCP_PROJECT environment variable is required for BigQuery integration")
    
    totango_client = BigQueryUsageClient(
        project_id=gcp_project,
        dataset_id=bigquery_dataset_id,
        table_id=bigquery_table_id,
    )
    logger.info(f"Using BigQueryUsageClient: {gcp_project}.{bigquery_dataset_id}.{bigquery_table_id}")

    # TODO: Replace with real UiUsageClient when implemented
    # For now, use FakeUiUsageClient with empty map
    ui_client = FakeUiUsageClient(exports_map={})
    logger.warning("Using FakeUiUsageClient - replace with real client in production")

    # Call run_billing_once
    line_items, errors, draft_subject, slack_message = run_billing_once(
        today=today,
        sheet_client=sheet_client,
        totango_client=totango_client,
        ui_client=ui_client,
        proofs_base_dir=None,  # Use default proofs directory
    )

    logger.info(f"Processed {len(line_items)} line items, {len(errors)} errors")

    # Use create_draft_via_gmail_api() to create the draft
    month, year = get_previous_month(today)
    try:
        draft_id = create_draft_via_gmail_api(
            user_email=gmail_user_email,
            month=month,
            year=year,
            line_items=line_items,
        )
        logger.info(f"Created Gmail draft: {draft_id}")
    except Exception as e:
        logger.error(f"Failed to create Gmail draft: {e}", exc_info=True)
        raise

    # Use post_billing_summary_to_slack() to send the summary
    try:
        post_billing_summary_to_slack(
            slack_token=slack_bot_token,
            user_id=slack_user_id,
            message=slack_message,
        )
        logger.info(f"Posted Slack summary to user {slack_user_id}")
    except Exception as e:
        logger.error(f"Failed to post Slack message: {e}", exc_info=True)
        raise

    logger.info("Production billing run completed successfully")
