import unittest
from src.github.client import GitHubClient

class TestGitHubClient(unittest.TestCase):

    def setUp(self):
        self.client = GitHubClient()

    def test_get_metrics(self):
        org = "test-org"
        metrics = self.client.get_metrics(org)
        self.assertIsInstance(metrics, dict)
        self.assertIn("some_metric_key", metrics)  # Replace with actual metric keys

if __name__ == "__main__":
    unittest.main()