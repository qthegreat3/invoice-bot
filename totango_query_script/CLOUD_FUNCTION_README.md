# Totango to BigQuery Cloud Function

This Google Cloud Function queries the Totango API for OPD API usage data and logs it to BigQuery.

## Setup

### 1. Create BigQuery Table

First, create the BigQuery table with the required schema:

```sql
CREATE TABLE `your-project-id.your-dataset.totango_logged_opd_api_usage` (
  customer_name STRING,
  api_usage_cnt INT64,
  usage_date DATE
);
```

### 2. Set Environment Variables

The Cloud Function requires the following environment variables:

**Required:**
- `TOTANGO_APP_TOKEN`: Your Totango API app token (e.g., `{v2}65b89064-6b07-4500-a950-cbbdc9ddb833`)
- `GCP_PROJECT`: Your Google Cloud Project ID

**Optional:**
- `BIGQUERY_DATASET_ID`: BigQuery dataset ID (defaults to `"default"`)
- `BIGQUERY_TABLE_ID`: BigQuery table ID (defaults to `"totango_logged_opd_api_usage"`)
- `TOTANGO_SERVICE_ID`: Totango service ID (defaults to `"SP-32840-01"`)

### 3. Deploy the Function

Deploy using the Google Cloud CLI:

```bash
gcloud functions deploy totango_to_bigquery \
  --gen2 \
  --runtime python311 \
  --region us-central1 \
  --source . \
  --entry-point totango_to_bigquery \
  --trigger-http \
  --allow-unauthenticated \
  --set-env-vars TOTANGO_APP_TOKEN="{v2}your-token-here",GCP_PROJECT="your-project-id",BIGQUERY_DATASET_ID="your-dataset",BIGQUERY_TABLE_ID="totango_logged_opd_api_usage"
```

Or for a scheduled trigger (Cloud Scheduler):

```bash
gcloud functions deploy totango_to_bigquery \
  --gen2 \
  --runtime python311 \
  --region us-central1 \
  --source . \
  --entry-point totango_to_bigquery \
  --trigger-http \
  --allow-unauthenticated \
  --set-env-vars TOTANGO_APP_TOKEN="{v2}your-token-here",GCP_PROJECT="your-project-id",BIGQUERY_DATASET_ID="your-dataset",BIGQUERY_TABLE_ID="totango_logged_opd_api_usage"

# Then create a Cloud Scheduler job
gcloud scheduler jobs create http totango-to-bigquery-daily \
  --location us-central1 \
  --schedule "0 2 * * *" \
  --uri "https://us-central1-your-project-id.cloudfunctions.net/totango_to_bigquery" \
  --http-method GET \
  --oidc-service-account-email your-service-account@your-project-id.iam.gserviceaccount.com
```

### 4. Set IAM Permissions

The Cloud Function's service account needs:
- BigQuery Data Editor role (to insert rows)
- BigQuery Job User role (to run insert jobs)

```bash
gcloud projects add-iam-policy-binding your-project-id \
  --member="serviceAccount:your-project-id@appspot.gserviceaccount.com" \
  --role="roles/bigquery.dataEditor"

gcloud projects add-iam-policy-binding your-project-id \
  --member="serviceAccount:your-project-id@appspot.gserviceaccount.com" \
  --role="roles/bigquery.jobUser"
```

## Testing Locally

You can test the function locally before deploying:

```python
from totango_to_bigquery import totango_to_bigquery

class MockRequest:
    pass

result = totango_to_bigquery(MockRequest())
print(result)
```

Make sure to set the environment variables before running:

```bash
export TOTANGO_APP_TOKEN="{v2}your-token-here"
export GCP_PROJECT="your-project-id"
export BIGQUERY_DATASET_ID="your-dataset"
export BIGQUERY_TABLE_ID="totango_logged_opd_api_usage"
```

## Function Behavior

1. **Queries Totango**: Makes a POST request to the Totango API with the configured query
2. **Parses Response**: Extracts `display_name` and the first value from `selected_fields` array for each hit
3. **Writes to BigQuery**: Inserts rows with:
   - `customer_name`: The `display_name` from Totango
   - `api_usage_cnt`: The integer value from `selected_fields[0]`
   - `usage_date`: Today's date

## Error Handling

The function logs errors and returns a status dictionary:
- On success: `{"status": "success", "message": "...", "rows_processed": N}`
- On error: `{"status": "error", "message": "...", "rows_processed": 0}`

