"""Google Cloud Function to query Totango and log OPD API usage to BigQuery."""

import json
import logging
import os
from datetime import date
from typing import Any

import requests
from google.cloud import bigquery

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# BigQuery configuration
PROJECT_ID = os.environ.get("GCP_PROJECT")
DATASET_ID = os.environ.get("BIGQUERY_DATASET_ID", "default")
TABLE_ID = os.environ.get("BIGQUERY_TABLE_ID", "totango_logged_opd_api_usage")

# Totango API configuration
TOTANGO_APP_TOKEN = os.environ.get("TOTANGO_APP_TOKEN")
TOTANGO_SERVICE_ID = os.environ.get("TOTANGO_SERVICE_ID", "SP-32840-01")
TOTANGO_API_URL = "https://api.totango.com/api/v1/search/accounts"


def query_totango() -> dict[str, Any]:
    """
    Query Totango API for OPD API usage data.
    
    Returns:
        JSON response from Totango API
        
    Raises:
        ValueError: If required environment variables are missing
        requests.RequestException: If API call fails
    """
    if not TOTANGO_APP_TOKEN:
        raise ValueError("TOTANGO_APP_TOKEN environment variable is required")
    
    # Build the query payload
    query_payload = {
        "terms": [
            {
                "type": "or",
                "or": [
                    {"type": "string", "term": "search_name", "contains": "Free"},
                    {"type": "string", "term": "search_name", "contains": "Vori"}
                ]
            }
        ],
        "count": 1000,
        "offset": 0,
        "fields": [
            {
                "type": "number_metric",
                "metric": "opd_api_usage_1764472343926",
                "field_display_name": "OPD API Usage",
                "source": "userdef"
            }
        ],
        "scope": "all"
    }
    
    # Prepare headers
    headers = {
        "app-token": TOTANGO_APP_TOKEN,
        "service-id": TOTANGO_SERVICE_ID,
        "Content-Type": "application/x-www-form-urlencoded"
    }
    
    # Prepare form data
    data = {
        "query": json.dumps(query_payload)
    }
    
    logger.info(f"Querying Totango API: {TOTANGO_API_URL}")
    
    try:
        response = requests.post(
            TOTANGO_API_URL,
            headers=headers,
            data=data,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Failed to query Totango API: {e}")
        raise


def parse_totango_response(response: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Parse Totango API response to extract customer usage data.
    
    Args:
        response: JSON response from Totango API
        
    Returns:
        List of dictionaries with customer_name, api_usage_cnt, usage_date
    """
    rows = []
    today = date.today()
    
    try:
        hits = response.get("response", {}).get("accounts", {}).get("hits", [])
        logger.info(f"Found {len(hits)} accounts in Totango response")
        
        for hit in hits:
            display_name = hit.get("display_name", "")
            selected_fields = hit.get("selected_fields", [])
            
            # Get the first (and typically only) value from selected_fields
            # This is the OPD API usage count
            api_usage_cnt = 0
            if selected_fields and len(selected_fields) > 0:
                try:
                    api_usage_cnt = int(selected_fields[0])
                except (ValueError, TypeError) as e:
                    logger.warning(
                        f"Could not parse api_usage_cnt for {display_name}: "
                        f"{selected_fields[0]}, error: {e}"
                    )
                    continue
            
            if not display_name:
                logger.warning(f"Skipping hit with no display_name: {hit}")
                continue
            
            rows.append({
                "customer_name": display_name,
                "api_usage_cnt": api_usage_cnt,
                "usage_date": today.isoformat()
            })
            
            logger.info(
                f"Parsed: {display_name} - {api_usage_cnt} API calls on {today}"
            )
        
        return rows
    except KeyError as e:
        logger.error(f"Unexpected response structure: {e}")
        logger.error(f"Response: {json.dumps(response, indent=2)}")
        raise ValueError(f"Failed to parse Totango response: {e}") from e


def write_to_bigquery(rows: list[dict[str, Any]]) -> None:
    """
    Write rows to BigQuery table.
    
    Args:
        rows: List of dictionaries with customer_name, api_usage_cnt, usage_date
        
    Raises:
        ValueError: If required environment variables are missing
        Exception: If BigQuery write fails
    """
    if not PROJECT_ID:
        raise ValueError("GCP_PROJECT environment variable is required")
    
    client = bigquery.Client(project=PROJECT_ID)
    table_ref = client.dataset(DATASET_ID).table(TABLE_ID)
    
    logger.info(
        f"Writing {len(rows)} rows to BigQuery: "
        f"{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}"
    )
    
    try:
        errors = client.insert_rows_json(table_ref, rows)
        if errors:
            logger.error(f"BigQuery insert errors: {errors}")
            raise RuntimeError(f"Failed to insert rows to BigQuery: {errors}")
        
        logger.info(f"Successfully inserted {len(rows)} rows to BigQuery")
    except Exception as e:
        logger.error(f"Failed to write to BigQuery: {e}", exc_info=True)
        raise


def totango_to_bigquery(request) -> dict[str, Any]:
    """
    Google Cloud Function entrypoint.
    
    This function:
    1. Queries Totango API for OPD API usage
    2. Parses the response to extract customer names and usage counts
    3. Writes the data to BigQuery table totango_logged_opd_api_usage
    
    Environment variables required:
    - TOTANGO_APP_TOKEN: Totango API app token
    - GCP_PROJECT: Google Cloud Project ID
    - BIGQUERY_DATASET_ID: BigQuery dataset ID (optional, defaults to "default")
    - BIGQUERY_TABLE_ID: BigQuery table ID (optional, defaults to "totango_logged_opd_api_usage")
    - TOTANGO_SERVICE_ID: Totango service ID (optional, defaults to "SP-32840-01")
    
    Args:
        request: Cloud Function request object (unused for scheduled functions)
        
    Returns:
        Dictionary with status and message
    """
    try:
        # Query Totango
        response = query_totango()
        
        # Parse response
        rows = parse_totango_response(response)
        
        if not rows:
            logger.warning("No rows to insert into BigQuery")
            return {
                "status": "success",
                "message": "No data to insert",
                "rows_processed": 0
            }
        
        # Write to BigQuery
        write_to_bigquery(rows)
        
        return {
            "status": "success",
            "message": f"Successfully processed {len(rows)} rows",
            "rows_processed": len(rows)
        }
        
    except Exception as e:
        logger.error(f"Function failed: {e}", exc_info=True)
        return {
            "status": "error",
            "message": str(e),
            "rows_processed": 0
        }

