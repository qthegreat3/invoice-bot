"""Tests for proof CSV generation."""

import csv
from datetime import date
from pathlib import Path

from app.models import CustomerConfig, DailyUsageRow, ExportEvent
from app.proofs import (
    slugify,
    write_totango_usage_csv,
    write_ui_exports_csv,
)


def test_slugify_simple():
    """Test slugify with simple names."""
    assert slugify("Acme Corp") == "acme-corp"
    assert slugify("Test Company") == "test-company"
    assert slugify("ABC Inc") == "abc-inc"


def test_slugify_with_special_characters():
    """Test slugify handles special characters."""
    assert slugify("Company & Co.") == "company-co"
    assert slugify("Test@Corp") == "testcorp"
    assert slugify("ABC-123 Corp") == "abc-123-corp"


def test_slugify_preserves_hyphens():
    """Test that existing hyphens are preserved."""
    assert slugify("Acme-Corp") == "acme-corp"
    assert slugify("Test-Company-LLC") == "test-company-llc"


def test_slugify_multiple_spaces():
    """Test that multiple spaces become single hyphens."""
    assert slugify("Acme   Corp") == "acme-corp"
    assert slugify("Test    Company") == "test-company"


def test_slugify_leading_trailing_spaces():
    """Test that leading/trailing spaces are handled."""
    assert slugify("  Acme Corp  ") == "acme-corp"
    assert slugify(" Test Company ") == "test-company"


def test_write_totango_usage_csv_creates_file(tmp_path: Path):
    """Test that write_totango_usage_csv creates the expected file."""
    customer = CustomerConfig(
        name="Acme Corp",
        billing_type="API",
        rate=0.15,
        active=True,
        platform_fee_month=None,
        totango_account_id="12345",
        orderly_customer_id=None,
        notes=None,
    )
    
    daily_usage = [
        DailyUsageRow(date=date(2025, 6, 1), count=100),
        DailyUsageRow(date=date(2025, 6, 2), count=150),
        DailyUsageRow(date=date(2025, 6, 3), count=200),
    ]
    
    result_path = write_totango_usage_csv(
        customer=customer,
        month=6,
        year=2025,
        daily_usage=daily_usage,
        base_dir=tmp_path,
    )
    
    # Check file exists
    expected_path = tmp_path / "2025-6" / "acme-corp_api_usage.csv"
    assert Path(result_path) == expected_path
    assert expected_path.exists()
    
    # Check CSV content
    with open(expected_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
        
        # Check header
        assert rows[0] == ["date", "calls"]
        
        # Check data rows
        assert rows[1] == ["2025-06-01", "100"]
        assert rows[2] == ["2025-06-02", "150"]
        assert rows[3] == ["2025-06-03", "200"]


def test_write_totango_usage_csv_empty_usage(tmp_path: Path):
    """Test that empty usage creates file with only header."""
    customer = CustomerConfig(
        name="Empty Corp",
        billing_type="API",
        rate=0.15,
        active=True,
        platform_fee_month=None,
        totango_account_id="12345",
        orderly_customer_id=None,
        notes=None,
    )
    
    result_path = write_totango_usage_csv(
        customer=customer,
        month=1,
        year=2025,
        daily_usage=[],
        base_dir=tmp_path,
    )
    
    expected_path = tmp_path / "2025-1" / "empty-corp_api_usage.csv"
    assert Path(result_path) == expected_path
    assert expected_path.exists()
    
    # Check CSV has only header
    with open(expected_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
        assert len(rows) == 1
        assert rows[0] == ["date", "calls"]


def test_write_totango_usage_csv_creates_subdirectory(tmp_path: Path):
    """Test that subdirectory is created if it doesn't exist."""
    customer = CustomerConfig(
        name="Test Corp",
        billing_type="API",
        rate=0.15,
        active=True,
        platform_fee_month=None,
        totango_account_id="12345",
        orderly_customer_id=None,
        notes=None,
    )
    
    daily_usage = [
        DailyUsageRow(date=date(2025, 12, 1), count=100),
    ]
    
    result_path = write_totango_usage_csv(
        customer=customer,
        month=12,
        year=2025,
        daily_usage=daily_usage,
        base_dir=tmp_path,
    )
    
    # Check subdirectory was created
    subdir = tmp_path / "2025-12"
    assert subdir.exists()
    assert subdir.is_dir()
    
    # Check file is in subdirectory
    assert Path(result_path).parent == subdir


def test_write_ui_exports_csv_creates_file(tmp_path: Path):
    """Test that write_ui_exports_csv creates the expected file."""
    customer = CustomerConfig(
        name="Acme Corp",
        billing_type="UI",
        rate=0.25,
        active=True,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id="ORD-001",
        notes=None,
    )
    
    exports = [
        ExportEvent(date=date(2025, 6, 5), npi_count=10, export_id="exp-001"),
        ExportEvent(date=date(2025, 6, 15), npi_count=20, export_id="exp-002"),
        ExportEvent(date=date(2025, 6, 25), npi_count=30, export_id="exp-003"),
    ]
    
    result_path = write_ui_exports_csv(
        customer=customer,
        month=6,
        year=2025,
        exports=exports,
        base_dir=tmp_path,
    )
    
    # Check file exists
    expected_path = tmp_path / "2025-6" / "acme-corp_ui_exports.csv"
    assert Path(result_path) == expected_path
    assert expected_path.exists()
    
    # Check CSV content
    with open(expected_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
        
        # Check header
        assert rows[0] == ["date", "export_id", "npi_count"]
        
        # Check data rows
        assert rows[1] == ["2025-06-05", "exp-001", "10"]
        assert rows[2] == ["2025-06-15", "exp-002", "20"]
        assert rows[3] == ["2025-06-25", "exp-003", "30"]


def test_write_ui_exports_csv_empty_exports(tmp_path: Path):
    """Test that empty exports creates file with only header."""
    customer = CustomerConfig(
        name="Empty Corp",
        billing_type="UI",
        rate=0.25,
        active=True,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id="ORD-001",
        notes=None,
    )
    
    result_path = write_ui_exports_csv(
        customer=customer,
        month=1,
        year=2025,
        exports=[],
        base_dir=tmp_path,
    )
    
    expected_path = tmp_path / "2025-1" / "empty-corp_ui_exports.csv"
    assert Path(result_path) == expected_path
    assert expected_path.exists()
    
    # Check CSV has only header
    with open(expected_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
        assert len(rows) == 1
        assert rows[0] == ["date", "export_id", "npi_count"]


def test_write_ui_exports_csv_creates_subdirectory(tmp_path: Path):
    """Test that subdirectory is created if it doesn't exist."""
    customer = CustomerConfig(
        name="Test Corp",
        billing_type="UI",
        rate=0.25,
        active=True,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id="ORD-001",
        notes=None,
    )
    
    exports = [
        ExportEvent(date=date(2025, 12, 1), npi_count=10, export_id="exp-001"),
    ]
    
    result_path = write_ui_exports_csv(
        customer=customer,
        month=12,
        year=2025,
        exports=exports,
        base_dir=tmp_path,
    )
    
    # Check subdirectory was created
    subdir = tmp_path / "2025-12"
    assert subdir.exists()
    assert subdir.is_dir()
    
    # Check file is in subdirectory
    assert Path(result_path).parent == subdir


def test_write_totango_usage_csv_returns_string_path(tmp_path: Path):
    """Test that returned path is a string."""
    customer = CustomerConfig(
        name="Test Corp",
        billing_type="API",
        rate=0.15,
        active=True,
        platform_fee_month=None,
        totango_account_id="12345",
        orderly_customer_id=None,
        notes=None,
    )
    
    daily_usage = [
        DailyUsageRow(date=date(2025, 6, 1), count=100),
    ]
    
    result_path = write_totango_usage_csv(
        customer=customer,
        month=6,
        year=2025,
        daily_usage=daily_usage,
        base_dir=tmp_path,
    )
    
    assert isinstance(result_path, str)
    assert result_path.endswith(".csv")


def test_write_ui_exports_csv_returns_string_path(tmp_path: Path):
    """Test that returned path is a string."""
    customer = CustomerConfig(
        name="Test Corp",
        billing_type="UI",
        rate=0.25,
        active=True,
        platform_fee_month=None,
        totango_account_id=None,
        orderly_customer_id="ORD-001",
        notes=None,
    )
    
    exports = [
        ExportEvent(date=date(2025, 6, 1), npi_count=10, export_id="exp-001"),
    ]
    
    result_path = write_ui_exports_csv(
        customer=customer,
        month=6,
        year=2025,
        exports=exports,
        base_dir=tmp_path,
    )
    
    assert isinstance(result_path, str)
    assert result_path.endswith(".csv")

