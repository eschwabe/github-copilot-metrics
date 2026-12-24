"""Minimal GitHub REST client."""
import requests

API_URL = "https://api.github.com"


class GitHubError(Exception):
    """A failed API call, described without request details."""

    def __init__(self, message, status=None, scopes=None):
        super().__init__(message)
        self.status = status
        self.scopes = scopes  # None when GitHub doesn't report scopes


class _BearerAuth(requests.auth.AuthBase):
    # An auth object, unlike a plain header, can't be overridden by ~/.netrc.
    def __init__(self, token):
        self._token = token

    def __call__(self, request):
        request.headers["Authorization"] = f"Bearer {self._token}"
        return request


class GitHubClient:
    def __init__(self, token, api_url=API_URL):
        self.api_url = api_url
        self.session = requests.Session()
        self.session.auth = _BearerAuth(token)
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2026-03-10",
            "User-Agent": "copilot-metrics",
        })

    def get(self, path, params=None):
        try:
            response = self.session.get(f"{self.api_url}{path}", params=params, timeout=30)
        except requests.RequestException as error:
            raise GitHubError(f"could not reach GitHub ({type(error).__name__})") from None
        try:
            body = response.json()
        except ValueError:
            body = None
        if response.status_code != 200:
            detail = body.get("message", "") if isinstance(body, dict) else ""
            header = response.headers.get("X-OAuth-Scopes")
            scopes = None if header is None else {s.strip() for s in header.split(",") if s.strip()}
            raise GitHubError(
                f"GitHub returned HTTP {response.status_code}" + (f": {detail}" if detail else ""),
                response.status_code, scopes,
            )
        if not isinstance(body, dict):
            raise GitHubError("GitHub returned an unexpected response")
        return body
