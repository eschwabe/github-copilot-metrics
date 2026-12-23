from github.client import GitHubClient
from bigquery.client import BigQueryClient
from config import (
    BIGQUERY_DATASET_ID,
    BIGQUERY_PROJECT_ID,
    BIGQUERY_TABLE_ID,
    GITHUB_API_TOKEN,
    GITHUB_API_URL,
    GITHUB_ORG,
)
from utils.logging import setup_logging

def main():
    setup_logging()

    # Initialize clients
    github_client = GitHubClient(GITHUB_ORG, GITHUB_API_TOKEN, GITHUB_API_URL)
    bigquery_client = BigQueryClient(BIGQUERY_PROJECT_ID)

    # Retrieve metrics data from GitHub Copilot API
    metrics_data = github_client.get_metrics()

    # Insert data into BigQuery
    table_id = f"{BIGQUERY_PROJECT_ID}.{BIGQUERY_DATASET_ID}.{BIGQUERY_TABLE_ID}"
    bigquery_client.insert_data(table_id, metrics_data)

if __name__ == "__main__":
    main()
