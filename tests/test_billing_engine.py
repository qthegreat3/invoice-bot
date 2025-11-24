"""Tests for billing engine core logic."""

from app.models import CustomerConfig, BillingLineItem
from app.billing_engine import compute_line_item


def test_compute_line_item_api_only_no_platform_fee():
    """Test API-only customer with no platform fee."""
    config = CustomerConfig(
        name="API Corp",
        billing_type="API",
        rate=0.15,
        active=True,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id=None,
        notes=None
    )
    result = compute_line_item(
        config=config,
        month=6,
        year=2025,
        api_usage_count=1000,
        ui_usage_count=0,
        proof_links=None
    )
    assert result.name == "API Corp"
    assert result.billing_type == "API"
    assert result.rate == 0.15
    assert result.api_usage_count == 1000
    assert result.ui_usage_count == 0
    assert result.usage_amount == 150.0  # 1000 * 0.15
    assert result.platform_fee == 0.0
    assert result.total == 150.0
    assert result.proof_links == []
    assert result.notes is None


def test_compute_line_item_ui_only_no_platform_fee():
    """Test UI-only customer with no platform fee."""
    config = CustomerConfig(
        name="UI Corp",
        billing_type="UI",
        rate=0.25,
        active=True,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id=None,
        notes="UI customer"
    )
    result = compute_line_item(
        config=config,
        month=6,
        year=2025,
        api_usage_count=0,
        ui_usage_count=200,
        proof_links=["https://example.com/proof1"]
    )
    assert result.name == "UI Corp"
    assert result.billing_type == "UI"
    assert result.rate == 0.25
    assert result.api_usage_count == 0
    assert result.ui_usage_count == 200
    assert result.usage_amount == 50.0  # 200 * 0.25
    assert result.platform_fee == 0.0
    assert result.total == 50.0
    assert result.proof_links == ["https://example.com/proof1"]
    assert result.notes == "UI customer"


def test_compute_line_item_api_and_ui_no_platform_fee():
    """Test API & UI customer with both usages, no platform fee."""
    config = CustomerConfig(
        name="Full Corp",
        billing_type="API & UI",
        rate=0.25,
        active=True,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id=None,
        notes=None
    )
    result = compute_line_item(
        config=config,
        month=6,
        year=2025,
        api_usage_count=500,
        ui_usage_count=300,
        proof_links=["link1", "link2"]
    )
    assert result.name == "Full Corp"
    assert result.billing_type == "API & UI"
    assert result.rate == 0.25
    assert result.api_usage_count == 500
    assert result.ui_usage_count == 300
    assert result.usage_amount == 200.0  # (500 + 300) * 0.25
    assert result.platform_fee == 0.0
    assert result.total == 200.0
    assert result.proof_links == ["link1", "link2"]
    assert result.notes is None


def test_compute_line_item_zero_usage_no_platform_fee():
    """Test zero-usage customer with no platform fee."""
    config = CustomerConfig(
        name="Zero Corp",
        billing_type="API",
        rate=0.15,
        active=True,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id=None,
        notes="No usage this month"
    )
    result = compute_line_item(
        config=config,
        month=6,
        year=2025,
        api_usage_count=0,
        ui_usage_count=0,
        proof_links=None
    )
    assert result.name == "Zero Corp"
    assert result.api_usage_count == 0
    assert result.ui_usage_count == 0
    assert result.usage_amount == 0.0  # (0 + 0) * 0.15
    assert result.platform_fee == 0.0
    assert result.total == 0.0
    assert result.proof_links == []
    assert result.notes == "No usage this month"


def test_compute_line_item_with_platform_fee_matching_month():
    """Test customer with platform fee month matching billing month."""
    config = CustomerConfig(
        name="Premium Corp",
        billing_type="API & UI",
        rate=0.25,
        active=True,
        platform_fee_month="June",  # Matches month=6
        totango_account_id=None,
        orderly_customer_id=None,
        notes="Premium tier"
    )
    result = compute_line_item(
        config=config,
        month=6,
        year=2025,
        api_usage_count=1000,
        ui_usage_count=500,
        proof_links=["proof1"]
    )
    assert result.name == "Premium Corp"
    assert result.api_usage_count == 1000
    assert result.ui_usage_count == 500
    assert result.usage_amount == 375.0  # (1000 + 500) * 0.25
    assert result.platform_fee == 2400.0
    assert result.total == 2775.0  # 375.0 + 2400.0
    assert result.proof_links == ["proof1"]
    assert result.notes == "Premium tier"


def test_compute_line_item_with_platform_fee_not_matching():
    """Test customer with platform fee month not matching billing month."""
    config = CustomerConfig(
        name="Standard Corp",
        billing_type="API",
        rate=0.15,
        active=True,
        platform_fee_month="January",  # Does not match month=6 (June)
        totango_account_id=None,
        orderly_customer_id=None,
        notes=None
    )
    result = compute_line_item(
        config=config,
        month=6,
        year=2025,
        api_usage_count=2000,
        ui_usage_count=0,
        proof_links=None
    )
    assert result.name == "Standard Corp"
    assert result.api_usage_count == 2000
    assert result.ui_usage_count == 0
    assert result.usage_amount == 300.0  # 2000 * 0.15
    assert result.platform_fee == 0.0  # Not matching month
    assert result.total == 300.0
    assert result.proof_links == []
    assert result.notes is None


def test_compute_line_item_platform_fee_january():
    """Test platform fee matching for January billing."""
    config = CustomerConfig(
        name="Jan Corp",
        billing_type="API",
        rate=0.15,
        active=True,
        platform_fee_month="January",  # Matches month=1
        totango_account_id=None,
        orderly_customer_id=None,
        notes=None
    )
    result = compute_line_item(
        config=config,
        month=1,
        year=2025,
        api_usage_count=100,
        ui_usage_count=0,
        proof_links=None
    )
    assert result.usage_amount == 15.0  # 100 * 0.15
    assert result.platform_fee == 2400.0  # January matches
    assert result.total == 2415.0


def test_compute_line_item_platform_fee_december():
    """Test platform fee matching for December billing."""
    config = CustomerConfig(
        name="Dec Corp",
        billing_type="UI",
        rate=0.25,
        active=True,
        platform_fee_month="December",  # Matches month=12
        totango_account_id=None,
        orderly_customer_id=None,
        notes="Year-end billing"
    )
    result = compute_line_item(
        config=config,
        month=12,
        year=2024,
        api_usage_count=0,
        ui_usage_count=400,
        proof_links=["dec-proof"]
    )
    assert result.usage_amount == 100.0  # 400 * 0.25
    assert result.platform_fee == 2400.0  # December matches
    assert result.total == 2500.0
    assert result.notes == "Year-end billing"
    assert result.proof_links == ["dec-proof"]

