"""Tests for SheetsClient abstraction."""

import pytest
from app.models import CustomerConfig
from app.sheets_client import SheetsClient, parse_customer_rows


def test_sheets_client_load_customers_with_rows():
    """Test loading customers from provided rows."""
    rows = [
        {
            "Customer Name": "Acme Corp",
            "Billing Type": "API & UI",
            "Rate": "0.25",
            "Active": "yes",
            "Platform Fee Month": "June",
            "Totango Account ID": "12345",
            "Orderly Customer ID": "ORD-001",
            "Notes": "Premium customer",
        },
        {
            "Customer Name": "Test Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "no",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
    ]
    
    client = SheetsClient(rows=rows)
    result = client.load_customers()
    
    # Should return the same as parse_customer_rows
    expected = parse_customer_rows(rows)
    assert len(result) == len(expected)
    assert len(result) == 2
    
    # Verify first customer
    assert result[0].name == "Acme Corp"
    assert result[0].billing_type == "API & UI"
    assert result[0].rate == 0.25
    assert result[0].active is True
    assert result[0].platform_fee_month == "June"
    assert result[0].totango_account_id == "12345"
    assert result[0].orderly_customer_id == "ORD-001"
    assert result[0].notes == "Premium customer"
    
    # Verify second customer
    assert result[1].name == "Test Corp"
    assert result[1].billing_type == "API"
    assert result[1].rate == 0.15
    assert result[1].active is False
    assert result[1].platform_fee_month is None
    assert result[1].totango_account_id is None
    assert result[1].orderly_customer_id is None
    assert result[1].notes is None
    
    # Verify it matches parse_customer_rows exactly
    assert result == expected


def test_sheets_client_load_customers_empty_rows():
    """Test loading customers from empty rows list."""
    client = SheetsClient(rows=[])
    result = client.load_customers()
    assert result == []
    assert len(result) == 0


def test_sheets_client_load_customers_no_rows_raises_value_error():
    """Test that load_customers raises ValueError when neither rows nor spreadsheet_id is provided."""
    client = SheetsClient(rows=None)
    with pytest.raises(ValueError, match="Either 'rows'.*or 'spreadsheet_id'"):
        client.load_customers()


def test_sheets_client_load_customers_multiple_calls():
    """Test that load_customers can be called multiple times."""
    rows = [
        {
            "Customer Name": "Corp A",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        }
    ]
    
    client = SheetsClient(rows=rows)
    result1 = client.load_customers()
    result2 = client.load_customers()
    
    # Should return the same results each time
    assert result1 == result2
    assert len(result1) == 1
    assert result1[0].name == "Corp A"


def test_sheets_client_with_whitespace_stripping():
    """Test that SheetsClient uses parse_customer_rows which handles whitespace."""
    rows = [
        {
            "Customer Name": "  Trimmed Corp  ",
            "Billing Type": "  API  ",
            "Rate": "  0.25  ",
            "Active": "  yes  ",
            "Platform Fee Month": "  June  ",
            "Totango Account ID": "  12345  ",
            "Orderly Customer ID": "  ORD-001  ",
            "Notes": "  Some notes  ",
        }
    ]
    
    client = SheetsClient(rows=rows)
    result = client.load_customers()
    
    assert len(result) == 1
    config = result[0]
    assert config.name == "Trimmed Corp"
    assert config.billing_type == "API"
    assert config.rate == 0.25
    assert config.active is True
    assert config.platform_fee_month == "June"
    assert config.totango_account_id == "12345"
    assert config.orderly_customer_id == "ORD-001"
    assert config.notes == "Some notes"


def test_sheets_client_preserves_row_order():
    """Test that SheetsClient preserves the order of rows."""
    rows = [
        {
            "Customer Name": "First Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
        {
            "Customer Name": "Second Corp",
            "Billing Type": "UI",
            "Rate": "0.25",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
        {
            "Customer Name": "Third Corp",
            "Billing Type": "API & UI",
            "Rate": "0.25",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
    ]
    
    client = SheetsClient(rows=rows)
    result = client.load_customers()
    
    assert len(result) == 3
    assert result[0].name == "First Corp"
    assert result[1].name == "Second Corp"
    assert result[2].name == "Third Corp"


def test_sheets_client_load_customers_from_google_sheets(monkeypatch):
    """Test loading customers from Google Sheets using monkeypatched method."""
    # Define test data that would come from Google Sheets
    fake_rows = [
        {
            "Customer Name": "Google Corp",
            "Billing Type": "API & UI",
            "Rate": "0.25",
            "Active": "yes",
            "Platform Fee Month": "January",
            "Totango Account ID": "totango-999",
            "Orderly Customer ID": "orderly-999",
            "Notes": "From Google Sheets",
        },
        {
            "Customer Name": "Another Corp",
            "Billing Type": "UI",
            "Rate": "0.15",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "orderly-888",
            "Notes": "",
        },
    ]
    
    # Monkeypatch _load_rows_from_google_sheets to return our fake data
    def mock_load_rows(self):
        return fake_rows
    
    # Patch the method before creating the client
    import app.sheets_client
    monkeypatch.setattr(
        app.sheets_client.SheetsClient,
        "_load_rows_from_google_sheets",
        mock_load_rows,
    )
    
    # Create client with spreadsheet_id (Google Sheets mode)
    client = SheetsClient(rows=None, spreadsheet_id="fake-spreadsheet-id")
    
    # Load customers - should use the monkeypatched method
    result = client.load_customers()
    
    # Verify results
    assert len(result) == 2
    
    # Verify first customer
    assert result[0].name == "Google Corp"
    assert result[0].billing_type == "API & UI"
    assert result[0].rate == 0.25
    assert result[0].active is True
    assert result[0].platform_fee_month == "January"
    assert result[0].totango_account_id == "totango-999"
    assert result[0].orderly_customer_id == "orderly-999"
    assert result[0].notes == "From Google Sheets"
    
    # Verify second customer
    assert result[1].name == "Another Corp"
    assert result[1].billing_type == "UI"
    assert result[1].rate == 0.15
    assert result[1].active is True
    assert result[1].platform_fee_month is None
    assert result[1].totango_account_id is None
    assert result[1].orderly_customer_id == "orderly-888"
    assert result[1].notes is None

