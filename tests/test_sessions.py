from conftest import MESSAGE, shutdown, start

from copilot_metrics.sources.cli_sessions import read_sessions


def test_complete_session(home):
    [session], bad = read_sessions(home("s1", start(), MESSAGE, shutdown()))
    assert bad == 0
    assert session["complete"] and session["credits"] == 10
    assert session["project"] == "octocat/app"
    assert (session["lines_added"], session["lines_removed"], session["files_changed"]) == (30, 10, 2)
    assert session["models"][0]["cache_read_tokens"] == 750


def test_resumed_session_uses_last_cumulative_totals(home):
    [session], _ = read_sessions(
        home("s1", start(), shutdown(credits=10), MESSAGE, shutdown(credits=25)))
    assert session["credits"] == 25 and session["shutdowns"] == 2 and session["complete"]


def test_session_active_after_shutdown_is_incomplete(home):
    [session], _ = read_sessions(home("s1", start(), shutdown(), MESSAGE))
    assert not session["complete"]


def test_unfinished_session_is_kept(home):
    [session], _ = read_sessions(home("s1", start(repository=None), MESSAGE))
    assert not session["complete"] and session["credits"] is None
    assert session["project"] == "folder"


def test_bad_and_unknown_lines_are_not_fatal(home):
    [session], bad = read_sessions(
        home("s1", start(), "{broken", '["list"]', {"type": "new.event"}, shutdown()))
    assert session["complete"] and bad == 2
