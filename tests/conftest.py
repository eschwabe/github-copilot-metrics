import json

import pytest

from copilot_metrics import auth, github

SECRET = "ghp_do_not_leak"
PROMPT = "my private prompt"
REPLY = "my private reply"
TOOL_OUTPUT = "my private tool output"


class Response:
    def __init__(self, body, status=200, headers=None):
        self.body, self.status_code, self.headers = body, status, headers or {}

    def json(self):
        return self.body


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    """No test may reach the network, gh, or real tokens."""
    for name in auth.ENV_VARS:
        monkeypatch.delenv(name, raising=False)

    def blocked(*args, **kwargs):
        raise OSError("blocked in tests")

    monkeypatch.setattr(auth.subprocess, "run", blocked)
    monkeypatch.setattr(github.requests.Session, "get", blocked)


@pytest.fixture
def api(monkeypatch):
    """Serve canned responses by path and record the calls."""
    routes, calls = {}, []

    def get(session, url, params=None, timeout=None):
        assert timeout
        path = url.removeprefix(github.API_URL)
        calls.append((path, params))
        answer = routes[path]
        return answer(params) if callable(answer) else answer

    monkeypatch.setattr(github.requests.Session, "get", get)
    get.routes, get.calls = routes, calls
    return get


def quota(plan="enterprise", used=1000):
    return Response({
        "login": "octocat", "copilot_plan": plan, "quota_reset_date": "2027-01-01",
        "quota_snapshots": {
            "chat": {"unlimited": True, "entitlement": 0, "credits_used": 0},
            "premium_interactions": {"unlimited": False, "entitlement": 5000, "credits_used": used},
        }})


def start(when="2026-12-05T10:00:00.000Z", repository="octocat/app"):
    return {"type": "session.start", "timestamp": when,
            "data": {"context": {"cwd": "/x/folder", "repository": repository}}}


def shutdown(credits=10, added=30, models=("model-a",)):
    share = credits / len(models)
    return {"type": "session.shutdown", "timestamp": "2026-12-05T11:00:00.000Z", "data": {
        "totalNanoAiu": credits * 1e9, "totalApiDurationMs": 2000,
        "codeChanges": {"linesAdded": added, "linesRemoved": 10, "filesModified": ["a", "b"]},
        "modelMetrics": {m: {
            "requests": {"count": 2, "cost": 1}, "totalNanoAiu": share * 1e9,
            "usage": {"inputTokens": 1000, "outputTokens": 200, "cacheReadTokens": 750,
                      "cacheWriteTokens": 50, "reasoningTokens": 5}} for m in models}}}


MESSAGE = {"type": "user.message", "timestamp": "2026-12-05T10:01:00.000Z", "data": {"content": PROMPT}}
ASSISTANT = {"type": "assistant.message", "timestamp": "2026-12-05T10:02:00.000Z", "data": {"content": REPLY}}
TOOL = {"type": "tool.execution_complete", "timestamp": "2026-12-05T10:03:00.000Z",
        "data": {"result": {"content": TOOL_OUTPUT}}}


@pytest.fixture
def home(tmp_path):
    def write(name, *events):
        folder = tmp_path / "copilot" / "session-state" / name
        folder.mkdir(parents=True, exist_ok=True)
        lines = [e if isinstance(e, str) else json.dumps(e) for e in events]
        (folder / "events.jsonl").write_text("\n".join(lines) + "\n")
        return tmp_path / "copilot"
    return write
