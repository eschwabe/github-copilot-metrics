"""Copilot CLI session logs. Only usage numbers and project names are read out."""
import json
from datetime import datetime, timezone
from pathlib import Path

NANO = 1e9  # the logs count credits in billionths


def read_sessions(copilot_home):
    """Return (sessions, number of unreadable lines)."""
    sessions, bad_lines = [], 0
    for path in sorted(Path(copilot_home).glob("session-state/*/events.jsonl")):
        session, bad = _read_session(path)
        bad_lines += bad
        if session:
            sessions.append(session)
    return sessions, bad_lines


def _read_session(path):
    started = project = totals = None
    shutdowns = bad = 0
    active_after_shutdown = False
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            if not line.strip():
                continue
            try:
                event = json.loads(line)
                kind, data = event["type"], event.get("data") or {}
                if kind == "session.start":
                    started = started or _utc(event["timestamp"])
                    project = _project(data.get("context") or {}) or project
                elif kind == "session.shutdown":
                    # Totals accumulate over the whole session, so a resumed
                    # session's last shutdown already includes the earlier ones.
                    totals = _totals(data)
                    shutdowns += 1
                    active_after_shutdown = False
                elif kind in ("user.message", "assistant.message"):
                    active_after_shutdown = True
            except (ValueError, KeyError, TypeError, AttributeError):
                bad += 1
    if started is None:
        return None, bad
    empty = {"credits": None, "api_ms": None, "lines_added": None,
             "lines_removed": None, "files_changed": None, "models": []}
    return {
        "session_id": path.parent.name, "started_at": started, "project": project,
        "complete": totals is not None and not active_after_shutdown,
        "shutdowns": shutdowns, **(totals or empty),
    }, bad


def _totals(data):
    code = data.get("codeChanges") or {}
    files = code.get("filesModified")
    models = []
    for name, metrics in (data.get("modelMetrics") or {}).items():
        usage = metrics.get("usage") or {}
        models.append({
            "model": name,
            "requests": (metrics.get("requests") or {}).get("count"),
            "input_tokens": usage.get("inputTokens"),
            "output_tokens": usage.get("outputTokens"),
            "cache_read_tokens": usage.get("cacheReadTokens"),
            "cache_write_tokens": usage.get("cacheWriteTokens"),
            "reasoning_tokens": usage.get("reasoningTokens"),
            "credits": _credits(metrics.get("totalNanoAiu")),
        })
    return {
        "credits": _credits(data.get("totalNanoAiu")),
        "api_ms": data.get("totalApiDurationMs"),
        "lines_added": code.get("linesAdded"),
        "lines_removed": code.get("linesRemoved"),
        "files_changed": len(files) if isinstance(files, list) else files,
        "models": models,
    }


def _credits(nano):
    return None if nano is None else nano / NANO


def _project(context):
    folder = context.get("gitRoot") or context.get("cwd")
    return context.get("repository") or (Path(folder).name if folder else None)


def _utc(text):
    moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return moment.astimezone(timezone.utc).replace(tzinfo=None)
