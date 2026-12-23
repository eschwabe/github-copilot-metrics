import requests
from config import GITHUB_API_URL, GITHUB_TOKEN

class GitHubClient:
    def __init__(self, org):
        self.org = org
        self.headers = {
            'Authorization': f'token {GITHUB_TOKEN}',
            'Accept': 'application/vnd.github.v3+json'
        }

    def get_metrics(self):
        url = f"{GITHUB_API_URL}/orgs/{self.org}/copilot/metrics"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()