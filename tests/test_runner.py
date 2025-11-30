"""Integration tests for the billing runner."""

from datetime import date
from pathlib import Path

import pytest

from app.models import CustomerConfig, DailyUsageRow, ExportEvent
from app.runner import run_billing_once
from app.sheets_client import SheetsClient
from app.totango_client import FakeTotangoUsageClient
from app.ui_usage_client import FakeUiUsageClient


@pytest.fixture
def tmp_proofs_dir(tmp_path):
    """Create a temporary directory for proof CSVs."""
    proofs_dir = tmp_path / "proofs"
    proofs_dir.mkdir()
    return proofs_dir


def test_run_billing_once_integration(tmp_proofs_dir):
    """
    Integration test that runs through the full billing flow with fake data.
    
    Uses datetime.date fixed today (2025-06-10) so previous month is May 2025.
    Creates a SheetsClient with a small set of rows (API-only, UI-only, API&UI customers).
    Creates FakeTotangoUsageClient and FakeUiUsageClient with deterministic data.
    Calls run_billing_once with a temporary proofs directory.
    """
    # Fixed date: 2025-06-10, so previous month is May 2025
    today = date(2025, 6, 10)
    
    # Create SheetsClient with test data
    # Customer 1: API-only customer
    # Customer 2: UI-only customer
    # Customer 3: API & UI customer
    # Customer 4: Inactive customer (should be filtered out)
    sheet_rows = [
        {
            "Customer Name": "API Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "totango-123",
            "Orderly Customer ID": "",
            "Notes": "",
        },
        {
            "Customer Name": "UI Corp",
            "Billing Type": "UI",
            "Rate": "0.25",
            "Active": "yes",
            "Platform Fee Month": "May",
            "Totango Account ID": "",
            "Orderly Customer ID": "orderly-456",
            "Notes": "UI customer",
        },
        {
            "Customer Name": "Full Corp",
            "Billing Type": "API & UI",
            "Rate": "0.25",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "totango-789",
            "Orderly Customer ID": "orderly-789",
            "Notes": "",
        },
        {
            "Customer Name": "Inactive Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "no",
            "Platform Fee Month": "",
            "Totango Account ID": "totango-inactive",
            "Orderly Customer ID": "",
            "Notes": "",
        },
    ]
    sheet_client = SheetsClient(rows=sheet_rows)
    
    # Create FakeTotangoUsageClient with deterministic data
    # May 2025: 2025-05-01 to 2025-05-31
    totango_usage_map = {
        "totango-123": [
            DailyUsageRow(date=date(2025, 5, 1), count=100),
            DailyUsageRow(date=date(2025, 5, 15), count=200),
            DailyUsageRow(date=date(2025, 5, 31), count=50),
            # Total: 350 calls
        ],
        "totango-789": [
            DailyUsageRow(date=date(2025, 5, 10), count=500),
            DailyUsageRow(date=date(2025, 5, 20), count=300),
            # Total: 800 calls
        ],
    }
    totango_client = FakeTotangoUsageClient(usage_map=totango_usage_map)
    
    # Create FakeUiUsageClient with deterministic data
    ui_exports_map = {
        "orderly-456": [
            ExportEvent(date=date(2025, 5, 5), npi_count=100, export_id="exp-1"),
            ExportEvent(date=date(2025, 5, 25), npi_count=150, export_id="exp-2"),
            # Total: 250 NPIs
        ],
        "orderly-789": [
            ExportEvent(date=date(2025, 5, 12), npi_count=200, export_id="exp-3"),
            ExportEvent(date=date(2025, 5, 28), npi_count=100, export_id="exp-4"),
            # Total: 300 NPIs
        ],
    }
    ui_client = FakeUiUsageClient(exports_map=ui_exports_map)
    
    # Call run_billing_once with temporary proofs directory
    line_items, errors, draft_subject, slack_message = run_billing_once(
        today=today,
        sheet_client=sheet_client,
        totango_client=totango_client,
        ui_client=ui_client,
        proofs_base_dir=str(tmp_proofs_dir),
    )
    
    # Assertions
    
    # line_items length matches active customers (3 active, 1 inactive)
    assert len(line_items) == 3, f"Expected 3 line items, got {len(line_items)}"
    
    # errors is empty (in this happy-path test)
    assert len(errors) == 0, f"Expected no errors, got {errors}"
    
    # draft_subject contains "Orderly Invoicing for May 2025"
    assert "Orderly Invoicing for May 2025" in draft_subject
    assert draft_subject == "Orderly Invoicing for May 2025"
    
    # slack_message contains the month/year and some customer names
    assert "May 2025" in slack_message
    assert "API Corp" in slack_message
    assert "UI Corp" in slack_message
    assert "Full Corp" in slack_message
    
    # Verify line items details
    
    # Find each customer's line item
    api_corp_item = next(item for item in line_items if item.name == "API Corp")
    ui_corp_item = next(item for item in line_items if item.name == "UI Corp")
    full_corp_item = next(item for item in line_items if item.name == "Full Corp")
    
    # API Corp: 350 calls @ $0.15 = $52.50, no platform fee
    assert api_corp_item.api_usage_count == 350
    assert api_corp_item.ui_usage_count == 0
    assert api_corp_item.usage_amount == 52.50  # 350 * 0.15
    assert api_corp_item.platform_fee == 0.0
    assert api_corp_item.total == 52.50
    assert len(api_corp_item.proof_links) == 1  # One API proof CSV
    assert api_corp_item.proof_links[0].endswith("api-corp_api_usage.csv")
    
    # UI Corp: 250 NPIs @ $0.25 = $62.50, platform fee $2400.00 (May matches)
    assert ui_corp_item.api_usage_count == 0
    assert ui_corp_item.ui_usage_count == 250
    assert ui_corp_item.usage_amount == 62.50  # 250 * 0.25
    assert ui_corp_item.platform_fee == 2400.0  # May matches platform_fee_month
    assert ui_corp_item.total == 2462.50  # 62.50 + 2400.00
    assert len(ui_corp_item.proof_links) == 1  # One UI proof CSV
    assert ui_corp_item.proof_links[0].endswith("ui-corp_ui_exports.csv")
    assert ui_corp_item.notes == "UI customer"
    
    # Full Corp: 800 calls + 300 NPIs = 1100 units @ $0.25 = $275.00, no platform fee
    assert full_corp_item.api_usage_count == 800
    assert full_corp_item.ui_usage_count == 300
    assert full_corp_item.usage_amount == 275.00  # 1100 * 0.25
    assert full_corp_item.platform_fee == 0.0
    assert full_corp_item.total == 275.00
    assert len(full_corp_item.proof_links) == 2  # Both API and UI proof CSVs
    assert any("full-corp_api_usage.csv" in link for link in full_corp_item.proof_links)
    assert any("full-corp_ui_exports.csv" in link for link in full_corp_item.proof_links)
    
    # Verify proof files were created
    proof_files = list(tmp_proofs_dir.rglob("*.csv"))
    assert len(proof_files) == 4, f"Expected 4 proof CSV files, found {len(proof_files)}"
    
    # Verify totals match expected values
    total_usage_amount = sum(item.usage_amount for item in line_items)
    total_platform_fee = sum(item.platform_fee for item in line_items)
    total_billing = sum(item.total for item in line_items)
    
    expected_total_usage = 52.50 + 62.50 + 275.00  # 390.00
    expected_total_platform = 2400.00
    expected_total_billing = 390.00 + 2400.00  # 2790.00
    
    assert total_usage_amount == expected_total_usage
    assert total_platform_fee == expected_total_platform
    assert total_billing == expected_total_billing
    
    # Verify proof files exist and have correct structure
    for proof_file in proof_files:
        assert proof_file.exists()
        content = proof_file.read_text()
        assert len(content) > 0
        # Check that CSV has header
        assert "date" in content.lower()


def test_run_billing_production_smoke(monkeypatch, tmp_path):
    """
    Smoke test for run_billing_production that monkeypatches network calls.
    
    This test verifies that run_billing_production:
    - Reads environment variables correctly
    - Calls run_billing_once with the right parameters
    - Calls create_draft_via_gmail_api with expected arguments
    - Calls post_billing_summary_to_slack with expected arguments
    """
    from datetime import date
    import sys
    from unittest.mock import MagicMock
    
    # Mock google.cloud.bigquery before importing anything that uses it
    mock_bigquery = MagicMock()
    sys.modules['google'] = MagicMock()
    sys.modules['google.cloud'] = MagicMock()
    sys.modules['google.cloud.bigquery'] = mock_bigquery
    
    from app.runner import run_billing_production
    
    # Set up environment variables
    monkeypatch.setenv("SHEETS_SPREADSHEET_ID", "test-spreadsheet-id")
    monkeypatch.setenv("SHEETS_WORKSHEET_NAME", "test-worksheet")
    monkeypatch.setenv("GMAIL_USER_EMAIL", "test@example.com")
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb-test-token")
    monkeypatch.setenv("SLACK_USER_ID", "U123456")
    monkeypatch.setenv("GCP_PROJECT", "test-project")
    monkeypatch.setenv("BIGQUERY_DATASET_ID", "test-dataset")
    monkeypatch.setenv("BIGQUERY_TABLE_ID", "totango_logged_opd_api_usage")
    monkeypatch.setenv("TOTANGO_APP_TOKEN", "totango-app-token")
    
    # Track calls to network functions
    gmail_calls = []
    slack_calls = []
    
    # Mock create_draft_via_gmail_api
    def mock_create_draft(user_email, month, year, line_items):
        gmail_calls.append({
            "user_email": user_email,
            "month": month,
            "year": year,
            "line_items": list(line_items),
        })
        return "draft-123"
    
    # Mock post_billing_summary_to_slack
    def mock_post_slack(slack_token, user_id, message):
        slack_calls.append({
            "slack_token": slack_token,
            "user_id": user_id,
            "message": message,
        })
    
    # Monkeypatch the network functions
    import app.runner
    monkeypatch.setattr(
        app.runner,
        "create_draft_via_gmail_api",
        mock_create_draft,
    )
    monkeypatch.setattr(
        app.runner,
        "post_billing_summary_to_slack",
        mock_post_slack,
    )
    
    # Also need to monkeypatch SheetsClient._load_rows_from_google_sheets
    # to avoid hitting real Google Sheets API
    def mock_load_rows(self):
        return [
            {
                "Customer Name": "Test Corp",
                "Billing Type": "API",
                "Rate": "0.15",
                "Active": "yes",
                "Platform Fee Month": "",
                "Totango Account ID": "",
                "Orderly Customer ID": "",
                "Notes": "",
            }
        ]
    
    import app.sheets_client
    monkeypatch.setattr(
        app.sheets_client.SheetsClient,
        "_load_rows_from_google_sheets",
        mock_load_rows,
    )
    
    # Mock BigQueryUsageClient.get_daily_usage to return test data
    def mock_get_daily_usage(self, account_id, start_date, end_date):
        from app.models import DailyUsageRow
        return [
            DailyUsageRow(date=date(2025, 5, 15), count=100),
            DailyUsageRow(date=date(2025, 5, 20), count=200),
        ]
    
    import app.totango_client
    monkeypatch.setattr(
        app.totango_client.BigQueryUsageClient,
        "get_daily_usage",
        mock_get_daily_usage,
    )
    
    # Run the production function
    today = date(2025, 6, 10)  # Previous month is May 2025
    run_billing_production(today)
    
    # Verify Gmail draft was created
    assert len(gmail_calls) == 1
    assert gmail_calls[0]["user_email"] == "test@example.com"
    assert gmail_calls[0]["month"] == 5  # May
    assert gmail_calls[0]["year"] == 2025
    assert len(gmail_calls[0]["line_items"]) == 1  # One active customer
    # Verify the line item has usage from BigQuery (100 + 200 = 300)
    line_item = gmail_calls[0]["line_items"][0]
    assert line_item.api_usage_count == 300
    
    # Verify Slack message was posted
    assert len(slack_calls) == 1
    assert slack_calls[0]["slack_token"] == "xoxb-test-token"
    assert slack_calls[0]["user_id"] == "U123456"
    assert "May 2025" in slack_calls[0]["message"]
    assert "Test Corp" in slack_calls[0]["message"]

