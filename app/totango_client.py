"""Totango API client for fetching customer usage data."""

from __future__ import annotations

import json
import logging
import os
from datetime import date
from typing import Iterable, Protocol

import requests

from .models import DailyUsageRow

logger = logging.getLogger(__name__)


class TotangoUsageClient(Protocol):
    """
    Protocol for fetching daily API usage for a given Totango account.
    """

    def get_daily_usage(
        self,
        account_id: str,
        start_date: date,
        end_date: date,
    ) -> Iterable[DailyUsageRow]:
        """
        Fetch daily usage data for a Totango account within a date range.
        
        Args:
            account_id: The Totango account ID
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            Iterable of DailyUsageRow objects for dates within the range
        """
        ...


class FakeTotangoUsageClient:
    """
    Fake implementation of TotangoUsageClient for testing.
    
    Uses an in-memory dictionary to store usage data by account ID.
    """

    def __init__(self, usage_map: dict[str, list[DailyUsageRow]]) -> None:
        """
        Initialize the fake client with usage data.
        
        Args:
            usage_map: Dictionary mapping account IDs to lists of DailyUsageRow objects
        """
        self._usage_map = usage_map

    def get_daily_usage(
        self,
        account_id: str,
        start_date: date,
        end_date: date,
    ) -> Iterable[DailyUsageRow]:
        """
        Return only rows within the requested date range.
        
        Args:
            account_id: The Totango account ID
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            List of DailyUsageRow objects filtered by date range
        """
        rows = self._usage_map.get(account_id, [])
        return [
            r for r in rows
            if start_date <= r.date <= end_date
        ]


class TotangoSearchUsageClient:
    """
    Real TotangoUsageClient that calls the Totango Search API.

    It replays the curl request described in onboarding docs and extracts the
    "NPD API Usage Count" from the response. The API returns aggregated usage
    counts rather than per-day data, so we synthesize DailyUsageRow entries
    using the requested end_date to keep the protocol contract.
    """

    _DEFAULT_FIELDS = [
        {"type": "string_attribute", "attribute": "Account Type", "field_display_name": "Account Type"},
        {"type": "string_attribute", "attribute": "Status", "field_display_name": "Status"},
        {"type": "string", "term": "health", "field_display_name": "Health rank"},
        {"type": "number_attribute", "attribute": "Contract Value", "field_display_name": "Contract Value", "desc": True},
        {"type": "string", "term": "display_name", "field_display_name": "name"},
        {"type": "activity_aggregation", "activity": "By Activity", "field_display_name": "By Activity (30d)", "duration": 30},
        {
            "type": "number_metric",
            "metric": "npd_api_usage_count_1644534986138",
            "field_display_name": "NPD API Usage Count",
            "source": "userdef",
        },
    ]

    def __init__(
        self,
        app_token: str,
        base_url: str = "https://api.totango.com/api/v1",
        timeout: float = 30.0,
    ) -> None:
        """
        Initialize the search-based Totango client.

        Args:
            app_token: Totango application token (app-token header)
            base_url: Base URL for Totango API
            timeout: Request timeout in seconds
        """
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "app-token": app_token,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )

    def get_daily_usage(
        self,
        account_id: str,
        start_date: date,
        end_date: date,
    ) -> Iterable[DailyUsageRow]:
        """
        Call the Totango Search API and return synthesized DailyUsageRow data.

        Args:
            account_id: Totango account identifier (matched against name/display_name)
            start_date: Unused (API returns aggregated totals), included for protocol
            end_date: Used as the date for synthesized DailyUsageRow entries

        Returns:
            Iterable of DailyUsageRow. If the account is not found or the usage
            value is missing, an empty list is returned.
        """
        payload = self._build_payload(account_id)
        url = f"{self._base_url}/search/accounts"

        response = self._session.post(
            url,
            data={"query": json.dumps(payload)},
            timeout=self._timeout,
        )
        response.raise_for_status()
        body = response.json()

        hits = (
            body.get("response", {})
            .get("accounts", {})
            .get("hits", [])
        )

        rows: list[DailyUsageRow] = []
        target = self._normalize(account_id)

        for hit in hits:
            name = self._normalize(hit.get("name", ""))
            display_name = self._normalize(hit.get("display_name", ""))

            if target not in {name, display_name}:
                continue

            selected_fields = hit.get("selected_fields") or []
            if not selected_fields:
                logger.debug("Totango hit missing selected_fields for account %s", account_id)
                continue

            usage_value = selected_fields[-1]
            try:
                usage_count = int(usage_value)
            except (TypeError, ValueError):
                logger.warning(
                    "Unable to parse Totango usage value %r for account %s",
                    usage_value,
                    account_id,
                )
                continue

            rows.append(DailyUsageRow(date=end_date, count=usage_count))

        return rows

    def _build_payload(self, account_id: str) -> dict:
        """Construct the request payload mirroring the provided curl example."""
        return {
            "terms": [
                {
                    "type": "string",
                    "term": "search_name",
                    "contains": account_id,
                }
            ],
            "count": 1000,
            "offset": 0,
            "fields": self._DEFAULT_FIELDS,
            "scope": "all",
        }

    @staticmethod
    def _normalize(value: str) -> str:
        """Lowercase and strip spaces for fuzzy comparisons."""
        return value.lower().replace(" ", "") if value else ""


class BigQueryUsageClient:
    """
    BigQuery-backed implementation of TotangoUsageClient.
    
    Queries BigQuery table totango_logged_opd_api_usage to fetch daily API usage
    data for customers. Matches customers by name and aggregates usage by date.
    """

    def __init__(
        self,
        project_id: str | None = None,
        dataset_id: str | None = None,
        table_id: str = "totango_logged_opd_api_usage",
    ) -> None:
        """
        Initialize the BigQuery usage client.
        
        Args:
            project_id: Google Cloud Project ID. If None, uses GCP_PROJECT env var.
            dataset_id: BigQuery dataset ID. If None, uses BIGQUERY_DATASET_ID env var or "default".
            table_id: BigQuery table ID (defaults to "totango_logged_opd_api_usage")
        """
        try:
            from google.cloud import bigquery
        except ImportError as e:
            raise ImportError(
                "google-cloud-bigquery is required for BigQuery integration. "
                "Install it with: pip install google-cloud-bigquery"
            ) from e
        
        self._bigquery = bigquery
        self._project_id = project_id or os.getenv("GCP_PROJECT")
        self._dataset_id = dataset_id or os.getenv("BIGQUERY_DATASET_ID", "default")
        self._table_id = table_id
        
        if not self._project_id:
            raise ValueError(
                "GCP_PROJECT environment variable or project_id parameter is required"
            )

    def get_daily_usage(
        self,
        account_id: str,
        start_date: date,
        end_date: date,
    ) -> Iterable[DailyUsageRow]:
        """
        Query BigQuery for daily usage data for a customer within a date range.
        
        The account_id parameter is matched against customer_name in BigQuery.
        Results are grouped by usage_date and summed to handle multiple entries per day.
        
        Args:
            account_id: Customer name to match against customer_name in BigQuery
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            
        Returns:
            Iterable of DailyUsageRow objects, one per day with aggregated counts
        """
        client = self._bigquery.Client(project=self._project_id)
        
        # Build the query
        # We match customer_name (case-insensitive) and filter by date range
        # Group by date and sum the api_usage_cnt for each day
        query = f"""
        SELECT 
            usage_date,
            SUM(api_usage_cnt) AS total_usage
        FROM 
            `{self._project_id}.{self._dataset_id}.{self._table_id}`
        WHERE 
            LOWER(customer_name) = LOWER(@customer_name)
            AND usage_date >= @start_date
            AND usage_date <= @end_date
        GROUP BY 
            usage_date
        ORDER BY 
            usage_date
        """
        
        job_config = self._bigquery.QueryJobConfig(
            query_parameters=[
                self._bigquery.ScalarQueryParameter("customer_name", "STRING", account_id),
                self._bigquery.ScalarQueryParameter("start_date", "DATE", start_date),
                self._bigquery.ScalarQueryParameter("end_date", "DATE", end_date),
            ]
        )
        
        try:
            logger.info(
                f"Querying BigQuery for customer '{account_id}' "
                f"from {start_date} to {end_date}"
            )
            
            query_job = client.query(query, job_config=job_config)
            results = query_job.result()
            
            rows = []
            for row in results:
                rows.append(
                    DailyUsageRow(
                        date=row.usage_date,
                        count=int(row.total_usage) if row.total_usage else 0
                    )
                )
            
            logger.info(
                f"Found {len(rows)} days of usage data for customer '{account_id}'"
            )
            
            return rows
            
        except Exception as e:
            logger.error(
                f"Failed to query BigQuery for customer '{account_id}': {e}",
                exc_info=True
            )
            raise RuntimeError(
                f"BigQuery query failed for customer '{account_id}': {e}"
            ) from e
