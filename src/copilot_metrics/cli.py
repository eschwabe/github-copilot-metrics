"""Command line entry point."""
import argparse
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .auth import find_token
from .export import write_csvs
from .github import GitHubClient, GitHubError
from .report import write_report
from .sources.billing import MANAGED_PLANS, fetch_billing
from .sources.cli_sessions import read_sessions
from .sources.quota import fetch_quota
from .store import Store

DEFAULT_DB = Path("~/.local/share/copilot-metrics/metrics.duckdb")


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="copilot-metrics", description="Collect and analyze your GitHub Copilot usage.")
    parser.add_argument("command", nargs="?", default="run", choices=["run", "collect", "report"],
                        help="run = collect, then report (default)")
    parser.add_argument("--token", help="GitHub token; prefer gh or COPILOT_METRICS_TOKEN, "
                                        "because options end up in shell history")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="DuckDB file (default: %(default)s)")
    parser.add_argument("--out", type=Path, default=Path("output"),
                        help="folder for CSV and HTML files (default: ./output)")
    parser.add_argument("--since", type=date.fromisoformat, metavar="YYYY-MM-DD",
                        help="first day of billing data to fetch (default: 30 days ago)")
    parser.add_argument("--copilot-home", type=Path, default=Path("~/.copilot"),
                        help="Copilot CLI folder (default: %(default)s)")
    args = parser.parse_args(argv)
    today = datetime.now(timezone.utc).date()
    if args.since and not today - timedelta(days=730) <= args.since <= today:
        parser.error("--since must be within the last 24 months")
    args.since = args.since or today - timedelta(days=30)
    return args


def collect(store, args, now):
    """Run every source independently. Return True if none failed."""
    ok = True

    def record(source, status, reason):
        nonlocal ok
        ok = ok and status != "failed"
        store.add_run(source, now, status, reason)
        print(f"{source:<9}{status:<9}{reason}")

    home = args.copilot_home.expanduser()
    if not (home / "session-state").is_dir():
        record("sessions", "skipped", "no Copilot CLI logs found on this computer")
    else:
        try:
            sessions, bad = read_sessions(home)
            store.replace_sessions(sessions)
            done = sum(s["complete"] for s in sessions)
            record("sessions", "ok", f"{len(sessions)} sessions, {done} complete"
                   + (f"; skipped {bad} unreadable lines" if bad else ""))
        except OSError as error:
            record("sessions", "failed", f"could not read the logs ({error.strerror})")

    token = find_token(args.token)
    if not token:
        for source in ("quota", "billing"):
            record(source, "skipped", "no GitHub token; run gh auth login or set COPILOT_METRICS_TOKEN")
        return ok

    client = GitHubClient(token)
    login = plan = None
    try:
        login, plan, rows = fetch_quota(client, now)
        store.add_quota(rows)
        record("quota", "ok", f"{plan or 'unknown'} plan, {len(rows)} quotas")
    except GitHubError as error:
        record("quota", "failed", str(error))

    if plan in MANAGED_PLANS:
        record("billing", "skipped",
               f"not available for {plan} seats, which an organization pays for")
        return ok
    try:
        login, days = fetch_billing(client, login, args.since, now.date())
        store.replace_billing(login, days)
        record("billing", "ok", f"{sum(map(len, days.values()))} rows over {len(days)} days")
    except GitHubError as error:
        record("billing", "failed", str(error))
    return ok


def main(argv=None):
    args = parse_args(argv)
    now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    ok = True
    with Store(args.db.expanduser()) as store:
        if args.command != "report":
            ok = collect(store, args, now)
        if args.command != "collect":
            out = args.out.expanduser()
            for path in [*write_csvs(store, out), write_report(store, out, now)]:
                print(f"wrote {path}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
