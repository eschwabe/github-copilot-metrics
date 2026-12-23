import requests

class GitHubClient:
    def __init__(self, org, token, api_url="https://api.github.com"):
        self.org = org
        self.api_url = api_url
        self.headers = {
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json'
        }

    def get_metrics(self):
        url = f"{self.api_url}/orgs/{self.org}/copilot/metrics"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()
