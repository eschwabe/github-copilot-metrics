import csv
from datetime import datetime, timedelta, timezone

import pytest
import requests
from conftest import (ASSISTANT, MESSAGE, PROMPT, REPLY, SECRET, TOOL, TOOL_OUTPUT, Response, quota,
                      shutdown, start)

from copilot_metrics.cli import main
from copilot_metrics.store import Store

BILLING = "/users/octocat/settings/billing/ai_credit/usage"
QUOTA = "/copilot_internal/user"
ITEM = {"product": "Copilot", "sku": "AI credits", "model": "model-a", "unitType": "credits",
        "pricePerUnit": 0.01, "grossQuantity": 100, "grossAmount": 1.0, "discountQuantity": 60,
        "discountAmount": 0.6, "netQuantity": 40, "netAmount": 0.4, "tokenInput": 9, "tokenOutput": 8,
        "tokenCacheRead": 7, "tokenCacheWrite": 6}


@pytest.fixture
def run(tmp_path):
    def go(*args, token=SECRET):
        return main([*args, "--db", str(tmp_path / "m.duckdb"), "--out", str(tmp_path / "out"),
                     "--copilot-home", str(tmp_path / "copilot"), *(["--token", token] if token else [])])
    return go


def rows(tmp_path, sql):
    with Store(tmp_path / "m.duckdb") as store:
        return store.query(sql)


def runs(tmp_path):
    return {r["source"]: (r["status"], r["reason"]) for r in rows(tmp_path, "SELECT * FROM source_runs")}


def days_ago(n):
    return (datetime.now(timezone.utc).date() - timedelta(days=n)).isoformat()


def test_enterprise_run_twice(run, api, home, tmp_path, capsys):
    home("s1", start(), MESSAGE, ASSISTANT, TOOL, shutdown())
    api.routes[QUOTA] = quota()
    assert run() == 0 and run() == 0
    assert [path for path, _ in api.calls] == [QUOTA, QUOTA]  # billing is never requested
    assert runs(tmp_path)["billing"][0] == "skipped"
    assert rows(tmp_path, "SELECT count(*) AS n FROM cli_sessions") == [{"n": 1}]
    assert rows(tmp_path, "SELECT count(*) AS n FROM cli_session_models") == [{"n": 1}]
    assert rows(tmp_path, "SELECT count(*) AS n FROM quota_snapshots WHERE NOT unlimited") == [{"n": 2}]
    assert not (tmp_path / "out/billing_daily.csv").exists()
    [session] = csv.DictReader(open(tmp_path / "out/sessions.csv"))
    assert session["credits"] == "10.0"

    printed = capsys.readouterr()
    saved = b"".join(p.read_bytes() for p in [tmp_path / "m.duckdb", *(tmp_path / "out").iterdir()])
    for private in (SECRET, PROMPT, REPLY, TOOL_OUTPUT):
        assert private not in printed.out + printed.err
        assert private.encode() not in saved


def test_individual_billing_is_fetched_by_day_and_replaced(run, api, tmp_path):
    api.routes[QUOTA] = quota(plan="individual")
    api.routes[BILLING] = Response({"usageItems": [ITEM]})
    assert run("--since", days_ago(2)) == 0 and run("--since", days_ago(2)) == 0
    assert rows(tmp_path, "SELECT count(*) AS n, count(DISTINCT day) AS d, sum(net_amount)::DECIMAL(9,2)::DOUBLE AS net "
                "FROM billing_daily") == [{"n": 3, "d": 3, "net": 1.2}]
    assert (tmp_path / "out/billing_daily.csv").exists()
    assert "Credits per day" in (tmp_path / "out/report.html").read_text()


def test_missing_scope_says_how_to_fix_it(run, api, tmp_path):
    api.routes[QUOTA] = quota(plan="individual")
    api.routes[BILLING] = Response({"message": "Not Found"}, 404, {"X-OAuth-Scopes": "repo, gist"})
    assert run() == 1
    status, reason = runs(tmp_path)["billing"]
    assert status == "failed" and "gh auth refresh -h github.com -s user" in reason


def test_failed_api_does_not_stop_other_sources(run, home, api, tmp_path):
    home("s1", start(), shutdown())

    def offline(params):
        raise requests.ConnectionError(f"details with {SECRET}")

    api.routes[QUOTA] = api.routes["/user"] = offline
    assert run() == 1
    result = runs(tmp_path)
    assert result["sessions"][0] == "ok"
    assert result["quota"] == ("failed", "could not reach GitHub (ConnectionError)")
    assert (tmp_path / "out/report.html").exists()


def test_without_token_or_logs(run, tmp_path):
    assert run(token=None) == 0
    assert {status for status, _ in runs(tmp_path).values()} == {"skipped"}
    assert "No Copilot CLI sessions" in (tmp_path / "out/report.html").read_text()


def test_report_on_empty_database_collects_nothing(run, tmp_path):
    assert run("report") == 0
    assert runs(tmp_path) == {}


def test_since_is_validated(run):
    for value in ("nonsense", "2001-01-01", days_ago(-5)):
        with pytest.raises(SystemExit):
            run("--since", value)
