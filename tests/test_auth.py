from types import SimpleNamespace

import requests

from copilot_metrics import auth
from copilot_metrics.github import GitHubClient


def test_token_order(monkeypatch):
    monkeypatch.setattr(auth.subprocess, "run",
                        lambda *a, **k: SimpleNamespace(returncode=0, stdout="from-gh\n"))
    assert auth.find_token() == "from-gh"
    for name in reversed(auth.ENV_VARS):
        monkeypatch.setenv(name, name.lower())
        assert auth.find_token() == name.lower()
    assert auth.find_token("option") == "option"


def test_no_token_when_gh_is_missing_or_signed_out(monkeypatch):
    assert auth.find_token() is None  # conftest makes gh unavailable
    monkeypatch.setattr(auth.subprocess, "run",
                        lambda *a, **k: SimpleNamespace(returncode=1, stdout=""))
    assert auth.find_token() is None


def test_netrc_cannot_replace_the_token(monkeypatch, tmp_path):
    netrc = tmp_path / "netrc"
    netrc.write_text("machine api.github.com login someone password other\n")
    netrc.chmod(0o600)
    monkeypatch.setenv("NETRC", str(netrc))
    request = requests.Request("GET", "https://api.github.com/user")
    prepared = GitHubClient("mine").session.prepare_request(request)
    assert prepared.headers["Authorization"] == "Bearer mine"
