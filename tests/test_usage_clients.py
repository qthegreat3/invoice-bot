"""Tests for usage client interfaces and fake implementations."""

from datetime import date

from app.models import DailyUsageRow, ExportEvent
from app.totango_client import (
    FakeTotangoUsageClient,
    TotangoUsageClient,
    TotangoSearchUsageClient,
)
from app.ui_usage_client import FakeUiUsageClient, UiUsageClient


def test_fake_totango_usage_client_filters_by_date():
    """Test that FakeTotangoUsageClient filters usage by date range."""
    # Create usage data with dates spanning multiple months
    usage_map = {
        "account-123": [
            DailyUsageRow(date=date(2025, 5, 15), count=100),
            DailyUsageRow(date=date(2025, 5, 20), count=150),
            DailyUsageRow(date=date(2025, 6, 1), count=200),
            DailyUsageRow(date=date(2025, 6, 10), count=250),
            DailyUsageRow(date=date(2025, 6, 30), count=300),
            DailyUsageRow(date=date(2025, 7, 5), count=350),
        ],
        "account-456": [
            DailyUsageRow(date=date(2025, 6, 15), count=50),
        ],
    }
    
    client = FakeTotangoUsageClient(usage_map)
    
    # Request June 2025 data
    result = list(client.get_daily_usage(
        account_id="account-123",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 6, 30)
    ))
    
    # Should only return June dates
    assert len(result) == 3
    assert result[0].date == date(2025, 6, 1)
    assert result[0].count == 200
    assert result[1].date == date(2025, 6, 10)
    assert result[1].count == 250
    assert result[2].date == date(2025, 6, 30)
    assert result[2].count == 300


def test_fake_totango_usage_client_inclusive_date_range():
    """Test that date range is inclusive on both ends."""
    usage_map = {
        "account-123": [
            DailyUsageRow(date=date(2025, 6, 1), count=100),
            DailyUsageRow(date=date(2025, 6, 15), count=200),
            DailyUsageRow(date=date(2025, 6, 30), count=300),
        ],
    }
    
    client = FakeTotangoUsageClient(usage_map)
    
    # Request exact start and end dates
    result = list(client.get_daily_usage(
        account_id="account-123",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 6, 30)
    ))
    
    assert len(result) == 3
    assert all(r.date >= date(2025, 6, 1) and r.date <= date(2025, 6, 30) for r in result)


def test_fake_totango_usage_client_no_matching_dates():
    """Test that empty result is returned when no dates match."""
    usage_map = {
        "account-123": [
            DailyUsageRow(date=date(2025, 5, 15), count=100),
            DailyUsageRow(date=date(2025, 7, 15), count=200),
        ],
    }
    
    client = FakeTotangoUsageClient(usage_map)
    
    # Request June data, but we only have May and July
    result = list(client.get_daily_usage(
        account_id="account-123",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 6, 30)
    ))
    
    assert len(result) == 0


def test_fake_totango_usage_client_unknown_account():
    """Test that unknown account returns empty result."""
    usage_map = {
        "account-123": [
            DailyUsageRow(date=date(2025, 6, 15), count=100),
        ],
    }
    
    client = FakeTotangoUsageClient(usage_map)
    
    # Request data for account that doesn't exist
    result = list(client.get_daily_usage(
        account_id="unknown-account",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 6, 30)
    ))
    
    assert len(result) == 0


def test_fake_totango_usage_client_single_day_range():
    """Test filtering for a single day."""
    usage_map = {
        "account-123": [
            DailyUsageRow(date=date(2025, 6, 15), count=100),
            DailyUsageRow(date=date(2025, 6, 16), count=200),
        ],
    }
    
    client = FakeTotangoUsageClient(usage_map)
    
    result = list(client.get_daily_usage(
        account_id="account-123",
        start_date=date(2025, 6, 15),
        end_date=date(2025, 6, 15)
    ))
    
    assert len(result) == 1
    assert result[0].date == date(2025, 6, 15)
    assert result[0].count == 100


def test_fake_ui_usage_client_filters_by_date():
    """Test that FakeUiUsageClient filters exports by date range."""
    exports_map = {
        "customer-001": [
            ExportEvent(date=date(2025, 5, 10), npi_count=10, export_id="exp-1"),
            ExportEvent(date=date(2025, 6, 5), npi_count=20, export_id="exp-2"),
            ExportEvent(date=date(2025, 6, 15), npi_count=30, export_id="exp-3"),
            ExportEvent(date=date(2025, 6, 25), npi_count=40, export_id="exp-4"),
            ExportEvent(date=date(2025, 7, 5), npi_count=50, export_id="exp-5"),
        ],
        "customer-002": [
            ExportEvent(date=date(2025, 6, 20), npi_count=15, export_id="exp-6"),
        ],
    }
    
    client = FakeUiUsageClient(exports_map)
    
    # Request June 2025 data
    result = list(client.get_exports(
        customer_id="customer-001",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 6, 30)
    ))
    
    # Should only return June dates
    assert len(result) == 3
    assert result[0].date == date(2025, 6, 5)
    assert result[0].npi_count == 20
    assert result[0].export_id == "exp-2"
    assert result[1].date == date(2025, 6, 15)
    assert result[1].npi_count == 30
    assert result[1].export_id == "exp-3"
    assert result[2].date == date(2025, 6, 25)
    assert result[2].npi_count == 40
    assert result[2].export_id == "exp-4"


def test_fake_ui_usage_client_inclusive_date_range():
    """Test that date range is inclusive on both ends."""
    exports_map = {
        "customer-001": [
            ExportEvent(date=date(2025, 6, 1), npi_count=10, export_id="exp-1"),
            ExportEvent(date=date(2025, 6, 15), npi_count=20, export_id="exp-2"),
            ExportEvent(date=date(2025, 6, 30), npi_count=30, export_id="exp-3"),
        ],
    }
    
    client = FakeUiUsageClient(exports_map)
    
    result = list(client.get_exports(
        customer_id="customer-001",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 6, 30)
    ))
    
    assert len(result) == 3
    assert all(e.date >= date(2025, 6, 1) and e.date <= date(2025, 6, 30) for e in result)


def test_fake_ui_usage_client_no_matching_dates():
    """Test that empty result is returned when no dates match."""
    exports_map = {
        "customer-001": [
            ExportEvent(date=date(2025, 5, 15), npi_count=10, export_id="exp-1"),
            ExportEvent(date=date(2025, 7, 15), npi_count=20, export_id="exp-2"),
        ],
    }
    
    client = FakeUiUsageClient(exports_map)
    
    # Request June data, but we only have May and July
    result = list(client.get_exports(
        customer_id="customer-001",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 6, 30)
    ))
    
    assert len(result) == 0


def test_fake_ui_usage_client_unknown_customer():
    """Test that unknown customer returns empty result."""
    exports_map = {
        "customer-001": [
            ExportEvent(date=date(2025, 6, 15), npi_count=10, export_id="exp-1"),
        ],
    }
    
    client = FakeUiUsageClient(exports_map)
    
    # Request data for customer that doesn't exist
    result = list(client.get_exports(
        customer_id="unknown-customer",
        start_date=date(2025, 6, 1),
        end_date=date(2025, 6, 30)
    ))
    
    assert len(result) == 0


def test_fake_ui_usage_client_single_day_range():
    """Test filtering for a single day."""
    exports_map = {
        "customer-001": [
            ExportEvent(date=date(2025, 6, 15), npi_count=10, export_id="exp-1"),
            ExportEvent(date=date(2025, 6, 16), npi_count=20, export_id="exp-2"),
        ],
    }
    
    client = FakeUiUsageClient(exports_map)
    
    result = list(client.get_exports(
        customer_id="customer-001",
        start_date=date(2025, 6, 15),
        end_date=date(2025, 6, 15)
    ))
    
    assert len(result) == 1
    assert result[0].date == date(2025, 6, 15)
    assert result[0].npi_count == 10
    assert result[0].export_id == "exp-1"


def test_totango_search_usage_client_parses_usage(monkeypatch):
    """Ensure TotangoSearchUsageClient pulls the last selected_fields value."""
    sample_response = {
        "response": {
            "accounts": {
                "hits": [
                    {
                        "name": "vorihealth",
                        "display_name": "vorihealth",
                        "selected_fields": ["Customer", "Paying", "red", 12000, "vorihealth", 0, 8261],
                    },
                    {
                        "name": "FreeMarketHealth",
                        "display_name": "Free Market Health",
                        "selected_fields": ["Customer", "Paying", "green", 2400, "Free Market Health", 0, 20067],
                    },
                ]
            }
        }
    }

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return sample_response

    captured = {}

    def fake_post(self, url, data, timeout):
        captured["url"] = url
        captured["data"] = data
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("app.totango_client.requests.Session.post", fake_post, raising=False)

    client = TotangoSearchUsageClient(app_token="token-123")
    results = list(
        client.get_daily_usage(
            account_id="vorihealth",
            start_date=date(2025, 5, 1),
            end_date=date(2025, 5, 31),
        )
    )

    assert len(results) == 1
    assert results[0].date == date(2025, 5, 31)
    assert results[0].count == 8261
    assert "query" in captured["data"]
    assert "vorihealth" in captured["data"]["query"]
    assert captured["url"].endswith("/search/accounts")


def test_totango_search_usage_client_filters_non_matches(monkeypatch):
    """Ensure we return empty results when the account is not in hits."""
    sample_response = {
        "response": {
            "accounts": {
                "hits": [
                    {
                        "name": "other",
                        "display_name": "Other",
                        "selected_fields": ["Customer", 0, 100],
                    }
                ]
            }
        }
    }

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return sample_response

    def fake_post(self, url, data, timeout):
        return FakeResponse()

    monkeypatch.setattr("app.totango_client.requests.Session.post", fake_post, raising=False)

    client = TotangoSearchUsageClient(app_token="token-123")
    results = list(
        client.get_daily_usage(
            account_id="missing",
            start_date=date(2025, 5, 1),
            end_date=date(2025, 5, 31),
        )
    )

    assert results == []

