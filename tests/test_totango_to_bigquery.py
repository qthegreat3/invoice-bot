"""Tests for Totango to BigQuery Cloud Function."""

import sys
from datetime import date
from unittest.mock import MagicMock

import pytest

# Mock google.cloud.bigquery before importing totango_to_bigquery
mock_bigquery = MagicMock()
sys.modules['google'] = MagicMock()
sys.modules['google.cloud'] = MagicMock()
sys.modules['google.cloud.bigquery'] = mock_bigquery

from totango_to_bigquery import parse_totango_response


def test_parse_totango_response():
    """Test parsing of Totango API response."""
    response = {
        "took": 9,
        "_revision": "dfc6275",
        "response": {
            "accounts": {
                "hits": [
                    {
                        "name": "vorihealth",
                        "display_name": "vorihealth",
                        "last_activity_time": 1764415575000,
                        "selected_fields": [1034],
                        "is_online": False
                    },
                    {
                        "name": "FreeMarketHealth",
                        "display_name": "Free Market Health",
                        "last_activity_time": 1764451825000,
                        "selected_fields": [687],
                        "is_online": False
                    }
                ],
                "stats": {},
                "total_hits": 2
            }
        },
        "service_id": "32840",
        "_type": "status",
        "_version": 1,
        "status": "success"
    }
    
    result = parse_totango_response(response)
    
    assert len(result) == 2
    
    # Check first customer
    assert result[0]["customer_name"] == "vorihealth"
    assert result[0]["api_usage_cnt"] == 1034
    assert result[0]["usage_date"] == date.today().isoformat()
    
    # Check second customer
    assert result[1]["customer_name"] == "Free Market Health"
    assert result[1]["api_usage_cnt"] == 687
    assert result[1]["usage_date"] == date.today().isoformat()


def test_parse_totango_response_empty_hits():
    """Test parsing with empty hits array."""
    response = {
        "response": {
            "accounts": {
                "hits": [],
                "stats": {},
                "total_hits": 0
            }
        },
        "status": "success"
    }
    
    result = parse_totango_response(response)
    assert len(result) == 0


def test_parse_totango_response_missing_display_name():
    """Test parsing skips hits without display_name."""
    response = {
        "response": {
            "accounts": {
                "hits": [
                    {
                        "name": "test",
                        "selected_fields": [100]
                    }
                ],
                "stats": {},
                "total_hits": 1
            }
        },
        "status": "success"
    }
    
    result = parse_totango_response(response)
    # Should skip the hit without display_name
    assert len(result) == 0


def test_parse_totango_response_invalid_usage_count():
    """Test parsing handles invalid usage count gracefully."""
    response = {
        "response": {
            "accounts": {
                "hits": [
                    {
                        "name": "test",
                        "display_name": "Test Customer",
                        "selected_fields": ["invalid"]
                    }
                ],
                "stats": {},
                "total_hits": 1
            }
        },
        "status": "success"
    }
    
    result = parse_totango_response(response)
    # Should skip the hit with invalid usage count
    assert len(result) == 0

