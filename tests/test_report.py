from datetime import date, datetime

import pytest
from conftest import shutdown, start

from copilot_metrics.report import grouped, month_before, nice_ceiling, render
from copilot_metrics.sources.cli_sessions import read_sessions
from copilot_metrics.store import Store

NOW = datetime(2026, 12, 22, 12)


@pytest.fixture
def page(home):
    def build(sessions):
        for name, events in sessions.items():
            root = home(name, *events)
        with Store(":memory:") as store:
            store.replace_sessions(read_sessions(root)[0])
            return render(store, NOW)
    return build


def test_ratios_leave_out_incomplete_sessions(page):
    html = page({"a": [start(), shutdown(credits=10)], "b": [start()]})
    assert "<b>1 of 2</b>" in html
    assert '<div class="value">10.0</div>' in html  # credits per session
    assert '<div class="value">4.0</div>' in html   # 40 lines / 10 credits
    assert '<div class="value">75%</div>' in html


def test_lines_are_not_credited_to_models_in_mixed_sessions(page):
    html = page({"a": [start(), shutdown(models=("model-a", "model-b"))]})
    models = html.split("Model comparison")[1].split("</section>")[0]
    cells = models.split("<tr>")[2].split("</td>")
    assert cells[7].endswith(">–") and cells[8].endswith(">–")


def test_logged_text_is_escaped(page):
    html = page({"a": [start(repository="<script>x</script>"), shutdown(models=('"><img src=x>',))]})
    assert "<script>x" not in html and "<img" not in html


def test_report_loads_nothing_external(page):
    html = page({"a": [start(), shutdown()]})
    assert "http" not in html and "src=" not in html


def test_grouping_keeps_empty_periods_and_totals():
    pairs = [(date(2026, 1, 30), 1), (date(2026, 2, 2), 2)]
    unit, data = grouped(pairs)
    assert unit == "day" and [v for _, v in data] == [1, 0, 0, 2]
    for last, expected in ((date(2026, 6, 1), "week"), (date(2028, 1, 1), "month")):
        unit, data = grouped([*pairs, (last, 4)])
        assert unit == expected and sum(v for _, v in data) == 7


def test_helpers():
    assert month_before(date(2027, 1, 1)) == date(2026, 12, 1)
    assert month_before(date(2026, 3, 31)) == date(2026, 2, 28)
    assert [nice_ceiling(v) for v in (0, 0.3, 7, 10, 41)] == [1, 0.4, 10, 10, 50]


def test_budget_trend_uses_the_last_snapshot_of_each_day():
    def snapshot(day, hour, used):
        return {"taken_at": datetime(2026, 12, day, hour), "login": "octocat", "plan": "enterprise",
                "quota_id": "premium", "unlimited": False, "used": used, "allowance": 5000,
                "reset_date": date(2027, 1, 1)}

    with Store(":memory:") as store:
        store.add_quota([snapshot(20, 9, 111), snapshot(20, 18, 222)])
        assert "once there are snapshots from two days" in render(store, NOW)
        store.add_quota([snapshot(21, 9, 333)])
        html = render(store, NOW)
    assert "222 credits" in html and "333 credits" in html and "111 credits" not in html
