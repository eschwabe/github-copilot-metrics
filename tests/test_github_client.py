import unittest
from unittest.mock import patch
from src.github.client import GitHubClient

class TestGitHubClient(unittest.TestCase):

    @patch('src.github.client.requests.get')
    def test_get_metrics(self, mock_get):
        expected = [{"date": "2025-02-16", "total_active_users": 1}]
        mock_get.return_value.json.return_value = expected
        client = GitHubClient("test-org", "test-token")

        metrics = client.get_metrics()

        self.assertEqual(metrics, expected)
        mock_get.assert_called_once_with(
            "https://api.github.com/orgs/test-org/copilot/metrics",
            headers=client.headers,
        )
        mock_get.return_value.raise_for_status.assert_called_once_with()

if __name__ == "__main__":
    unittest.main()
