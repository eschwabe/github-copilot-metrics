# README.md

# GitHub Copilot Metrics to BigQuery

This project retrieves data from the GitHub Copilot metrics API and stores the results into a BigQuery table. It is designed to run as part of a nightly cron job, ensuring that existing data in the BigQuery table is not overwritten.

## Project Structure

```
github-copilot-metrics
├── src
│   ├── main.py          # Entry point of the script
│   ├── config.py        # Configuration settings and environment variable loading
│   ├── github
│   │   └── client.py    # GitHub API client for retrieving metrics
│   ├── bigquery
│   │   └── client.py    # BigQuery client for data insertion
│   └── utils
│       └── logging.py    # Logging utilities
├── tests
│   ├── __init__.py      # Marks the tests directory as a package
│   ├── test_github_client.py  # Unit tests for GitHubClient
│   └── test_bigquery_client.py # Unit tests for BigQueryClient
├── requirements.txt      # Project dependencies
├── .env.example          # Example environment variables
└── README.md             # Project documentation
```

## Setup Instructions

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd github-copilot-metrics
   ```

2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up your environment variables by copying `.env.example` to `.env` and filling in the necessary values.

## Usage

To run the script, execute the following command:
```bash
python src/main.py
```

This will retrieve the metrics from the GitHub Copilot API and insert them into the specified BigQuery table.

## Cron Job Setup

To run the script nightly, you can set up a cron job. Open your crontab with:
```bash
crontab -e
```
And add the following line to run the script at midnight:
```
0 0 * * * /path/to/your/venv/bin/python /path/to/github-copilot-metrics/src/main.py
```

## License

This project is licensed under the MIT License. See the LICENSE file for details.