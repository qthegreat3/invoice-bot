"""Tests for parsing customer configuration rows."""

import pytest
from app.models import CustomerConfig
from app.sheets_client import parse_customer_rows, REQUIRED_COLUMNS


def test_parse_customer_rows_basic():
    """Test parsing a basic customer row with all fields."""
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
        }
    ]
    result = parse_customer_rows(rows)
    assert len(result) == 1
    config = result[0]
    assert config.name == "Acme Corp"
    assert config.billing_type == "API & UI"
    assert config.rate == 0.25
    assert config.active is True
    assert config.platform_fee_month == "June"
    assert config.totango_account_id == "12345"
    assert config.orderly_customer_id == "ORD-001"
    assert config.notes == "Premium customer"


def test_parse_customer_rows_multiple():
    """Test parsing multiple customer rows."""
    rows = [
        {
            "Customer Name": "Corp A",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "TA-001",
            "Orderly Customer ID": "",
            "Notes": "",
        },
        {
            "Customer Name": "Corp B",
            "Billing Type": "UI",
            "Rate": "0.25",
            "Active": "no",
            "Platform Fee Month": "January",
            "Totango Account ID": "",
            "Orderly Customer ID": "ORD-B",
            "Notes": "Inactive customer",
        },
    ]
    result = parse_customer_rows(rows)
    assert len(result) == 2
    
    assert result[0].name == "Corp A"
    assert result[0].billing_type == "API"
    assert result[0].rate == 0.15
    assert result[0].active is True
    assert result[0].platform_fee_month is None
    assert result[0].totango_account_id == "TA-001"
    assert result[0].orderly_customer_id is None
    assert result[0].notes is None
    
    assert result[1].name == "Corp B"
    assert result[1].billing_type == "UI"
    assert result[1].rate == 0.25
    assert result[1].active is False
    assert result[1].platform_fee_month == "January"
    assert result[1].totango_account_id is None
    assert result[1].orderly_customer_id == "ORD-B"
    assert result[1].notes == "Inactive customer"


def test_parse_customer_rows_active_case_insensitive():
    """Test that Active field is case-insensitive."""
    rows = [
        {
            "Customer Name": "Yes Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "Yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
        {
            "Customer Name": "YES Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "YES",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
        {
            "Customer Name": "No Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "no",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
        {
            "Customer Name": "NO Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "NO",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
        {
            "Customer Name": "Other Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "maybe",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        },
    ]
    result = parse_customer_rows(rows)
    assert len(result) == 5
    assert result[0].active is True  # "Yes"
    assert result[1].active is True  # "YES"
    assert result[2].active is False  # "no"
    assert result[3].active is False  # "NO"
    assert result[4].active is False  # "maybe"


def test_parse_customer_rows_empty_strings_to_none():
    """Test that empty strings for optional fields become None."""
    rows = [
        {
            "Customer Name": "Empty Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        }
    ]
    result = parse_customer_rows(rows)
    assert len(result) == 1
    config = result[0]
    assert config.platform_fee_month is None
    assert config.totango_account_id is None
    assert config.orderly_customer_id is None
    assert config.notes is None


def test_parse_customer_rows_whitespace_stripping():
    """Test that whitespace is stripped from values."""
    rows = [
        {
            "Customer Name": "  Trimmed Corp  ",
            "Billing Type": "  API & UI  ",
            "Rate": "  0.25  ",
            "Active": "  yes  ",
            "Platform Fee Month": "  June  ",
            "Totango Account ID": "  12345  ",
            "Orderly Customer ID": "  ORD-001  ",
            "Notes": "  Some notes  ",
        }
    ]
    result = parse_customer_rows(rows)
    assert len(result) == 1
    config = result[0]
    assert config.name == "Trimmed Corp"
    assert config.billing_type == "API & UI"
    assert config.rate == 0.25
    assert config.active is True
    assert config.platform_fee_month == "June"
    assert config.totango_account_id == "12345"
    assert config.orderly_customer_id == "ORD-001"
    assert config.notes == "Some notes"


def test_parse_customer_rows_invalid_rate():
    """Test that invalid rate values raise ValueError."""
    rows = [
        {
            "Customer Name": "Invalid Corp",
            "Billing Type": "API",
            "Rate": "not a number",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        }
    ]
    with pytest.raises(ValueError, match="Rate"):
        parse_customer_rows(rows)


def test_parse_customer_rows_empty_rate():
    """Test that empty rate raises ValueError."""
    rows = [
        {
            "Customer Name": "Empty Rate Corp",
            "Billing Type": "API",
            "Rate": "",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        }
    ]
    with pytest.raises(ValueError, match="Rate"):
        parse_customer_rows(rows)


def test_parse_customer_rows_zero_rate():
    """Test that zero rate is valid."""
    rows = [
        {
            "Customer Name": "Zero Rate Corp",
            "Billing Type": "API",
            "Rate": "0.0",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        }
    ]
    result = parse_customer_rows(rows)
    assert len(result) == 1
    assert result[0].rate == 0.0


def test_parse_customer_rows_negative_rate():
    """Test that negative rate is valid (parsing doesn't validate business rules)."""
    rows = [
        {
            "Customer Name": "Negative Rate Corp",
            "Billing Type": "API",
            "Rate": "-0.15",
            "Active": "yes",
            "Platform Fee Month": "",
            "Totango Account ID": "",
            "Orderly Customer ID": "",
            "Notes": "",
        }
    ]
    result = parse_customer_rows(rows)
    assert len(result) == 1
    assert result[0].rate == -0.15


def test_parse_customer_rows_empty_list():
    """Test parsing an empty list of rows."""
    result = parse_customer_rows([])
    assert result == []


def test_parse_customer_rows_whitespace_only_optional_fields():
    """Test that whitespace-only optional fields become None."""
    rows = [
        {
            "Customer Name": "Whitespace Corp",
            "Billing Type": "API",
            "Rate": "0.15",
            "Active": "yes",
            "Platform Fee Month": "   ",
            "Totango Account ID": "   ",
            "Orderly Customer ID": "   ",
            "Notes": "   ",
        }
    ]
    result = parse_customer_rows(rows)
    assert len(result) == 1
    config = result[0]
    assert config.platform_fee_month is None
    assert config.totango_account_id is None
    assert config.orderly_customer_id is None
    assert config.notes is None

