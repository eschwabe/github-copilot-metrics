import os
from github.client import GitHubClient
from bigquery.client import BigQueryClient
from config import GITHUB_ORG, BIGQUERY_TABLE_ID
from utils.logging import setup_logging

def main():
    setup_logging()
    
    # Initialize clients
    github_client = GitHubClient()
    bigquery_client = BigQueryClient()

    # Retrieve metrics data from GitHub Copilot API
    metrics_data = github_client.get_metrics(GITHUB_ORG)

    # Insert data into BigQuery
    bigquery_client.insert_data(BIGQUERY_TABLE_ID, metrics_data)

if __name__ == "__main__":
    main()