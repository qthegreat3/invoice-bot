"""Tests for domain models and date helper functions."""

import datetime
from app.models import CustomerConfig, DailyUsageRow, ExportEvent, BillingLineItem
from app.billing_engine import get_previous_month


def test_customer_config_creation():
    """Test creating a CustomerConfig dataclass."""
    config = CustomerConfig(
        name="Acme Corp",
        billing_type="API & UI",
        rate=0.25,
        active=True,
        platform_fee_month="2025-01",
        totango_account_id="12345",
        orderly_customer_id="ORD-001",
        notes="Premium customer"
    )
    assert config.name == "Acme Corp"
    assert config.billing_type == "API & UI"
    assert config.rate == 0.25
    assert config.active is True
    assert config.platform_fee_month == "2025-01"
    assert config.totango_account_id == "12345"
    assert config.orderly_customer_id == "ORD-001"
    assert config.notes == "Premium customer"


def test_customer_config_with_none_fields():
    """Test CustomerConfig with None optional fields."""
    config = CustomerConfig(
        name="Test Corp",
        billing_type="API",
        rate=0.15,
        active=False,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id=None,
        notes=None
    )
    assert config.name == "Test Corp"
    assert config.platform_fee_month is None
    assert config.totango_account_id is None
    assert config.orderly_customer_id is None
    assert config.notes is None


def test_daily_usage_row_creation():
    """Test creating a DailyUsageRow dataclass."""
    date = datetime.date(2025, 6, 10)
    row = DailyUsageRow(date=date, count=150)
    assert row.date == date
    assert row.count == 150


def test_export_event_creation():
    """Test creating an ExportEvent dataclass."""
    date = datetime.date(2025, 3, 15)
    event = ExportEvent(
        date=date,
        npi_count=42,
        export_id="EXP-2025-03-15-001"
    )
    assert event.date == date
    assert event.npi_count == 42
    assert event.export_id == "EXP-2025-03-15-001"


def test_billing_line_item_creation():
    """Test creating a BillingLineItem dataclass."""
    item = BillingLineItem(
        name="Acme Corp",
        billing_type="API & UI",
        rate=0.25,
        api_usage_count=1000,
        ui_usage_count=500,
        usage_amount=375.0,  # (1000 + 500) * 0.25
        platform_fee=2400.0,
        total=2775.0,  # 375.0 + 2400.0
        proof_links=["https://example.com/proof1", "https://example.com/proof2"],
        notes="Monthly billing"
    )
    assert item.name == "Acme Corp"
    assert item.billing_type == "API & UI"
    assert item.rate == 0.25
    assert item.api_usage_count == 1000
    assert item.ui_usage_count == 500
    assert item.usage_amount == 375.0
    assert item.platform_fee == 2400.0
    assert item.total == 2775.0
    assert len(item.proof_links) == 2
    assert item.notes == "Monthly billing"


def test_billing_line_item_with_no_platform_fee():
    """Test BillingLineItem with zero platform fee."""
    item = BillingLineItem(
        name="Test Corp",
        billing_type="API",
        rate=0.15,
        api_usage_count=2000,
        ui_usage_count=0,
        usage_amount=300.0,  # 2000 * 0.15
        platform_fee=0.0,
        total=300.0,
        proof_links=[],
        notes=None
    )
    assert item.platform_fee == 0.0
    assert item.total == 300.0
    assert item.notes is None


def test_get_previous_month_mid_year():
    """Test get_previous_month for a mid-year date."""
    today = datetime.date(2025, 6, 10)
    month, year = get_previous_month(today)
    assert month == 5
    assert year == 2025


def test_get_previous_month_january():
    """Test get_previous_month for a January date (should return December of previous year)."""
    today = datetime.date(2025, 1, 3)
    month, year = get_previous_month(today)
    assert month == 12
    assert year == 2024


def test_get_previous_month_february():
    """Test get_previous_month for a February date."""
    today = datetime.date(2025, 2, 15)
    month, year = get_previous_month(today)
    assert month == 1
    assert year == 2025

