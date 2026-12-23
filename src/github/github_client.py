import requests
import json
from datetime import datetime, timedelta

class GitHubClient:
    # ...existing code...

    def get_copilot_metrics(self, start_date: str, end_date: str):
        url = f"{self.base_url}/copilot/metrics"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json"
        }
        params = {
            "start_date": start_date,
            "end_date": end_date
        }
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json()

    def fetch_all_metrics(self, start_date: str, end_date: str):
        current_date = datetime.strptime(start_date, "%Y-%m-%d")
        end_date = datetime.strptime(end_date, "%Y-%m-%d")
        all_metrics = []

        while current_date <= end_date:
            metrics = self.get_copilot_metrics(current_date.strftime("%Y-%m-%d"), current_date.strftime("%Y-%m-%d"))
            all_metrics.extend(metrics)
            current_date += timedelta(days=1)

        return all_metrics
