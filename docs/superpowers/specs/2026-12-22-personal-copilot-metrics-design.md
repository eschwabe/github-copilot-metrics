# Redesign: personal GitHub Copilot metrics tool

## Context

`github-copilot-metrics` currently copies org-level Copilot metrics into BigQuery. It calls an org endpoint that GitHub's docs no longer list, and it needs admin access. The goal is a tool one person can run with their own GitHub login: collect their Copilot usage into DuckDB, export CSV, and render an HTML report that leads with **output and efficiency**.

Decided by the user: DuckDB replaces BigQuery; token from `gh`, an environment variable or a command line option; CSV and HTML outputs; all three data sources; built for the user but shareable.

## What the data allows (checked 2026-12-22)

| Source | Provides | Limits |
|---|---|---|
| Copilot CLI logs, `~/.copilot/session-state/*/events.jsonl` | Per session and model: tokens, cache use, credits, requests, API time; lines and files changed | Local machine only. 7 sessions on this Mac (Jul-Aug), 5 with final totals |
| Quota, `GET /copilot_internal/user` | Credits used, allowance, reset date | Undocumented; current total only, so history starts with the first snapshot |
| Billing, `GET /users/{u}/settings/billing/ai_credit/usage` | Credits, cost and tokens by model; 24 months | Only for self-paid plans; needs `user` scope. Not available on an enterprise-managed seat |

**Consequence:** lines changed exist only in CLI logs, and this month's usage is not in this Mac's logs. The first report will be sparse. It must state its coverage and never present CLI figures as total usage.

## Approach

A small Python package with one command, DuckDB as the store, and a single self-contained HTML file (inline CSS and SVG, no server, no CDN). Rejected: a local web dashboard (needs a running server, harder to share) and a notebook (poor as a repeatable command).

### Command

```
copilot-metrics [run|collect|report]      # run = collect + report, the default
  --token TOKEN      --db PATH            --out DIR (default ./output)
  --since YYYY-MM-DD (billing backfill, default 30 days)
  --copilot-home PATH (default ~/.copilot)
```

- **Token order:** `--token`, `COPILOT_METRICS_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN`, then `gh auth token`. Never stored, logged or shown in errors. README warns that `--token` lands in shell history.
- **Database:** defaults to `~/.local/share/copilot-metrics/metrics.duckdb`, outside the repo.
- **Failures are per source:** with no token or a failed API call, the other sources still run. Each source reports `ok`, `skipped` or `failed` with a reason. Exit is non-zero if any attempted source failed.
- **Missing `user` scope:** print `gh auth refresh -h github.com -s user`; never run it.

### Layout

```
pyproject.toml                  # uv/pip installable; deps: duckdb, requests; dev: pytest
src/copilot_metrics/
  cli.py  auth.py  store.py  export.py  report.py
  sources/quota.py  sources/billing.py  sources/cli_sessions.py
tests/  (with small synthetic fixtures)
```

Reuse the request, auth header and `raise_for_status` pattern from `src/github/client.py`, adding a timeout and API version header. Delete the rest of the old `src/`, the old tests and `requirements.txt`.

### DuckDB tables

- `quota_snapshots`: time, login, plan, quota id, used, allowance, reset date
- `cli_sessions`: session id, start, repo/folder name, API ms, lines added/removed, files changed, `complete` flag
- `cli_session_models`: session id, model, requests, input/output/cache read/cache write/reasoning tokens, credits
- `billing_daily`: day, product, sku, model, quantities, amounts, token counts
- `source_runs`: source, time, status, reason

Reruns must not duplicate: sessions replace by id, billing replaces by day (the response has no date per row, so request one day at a time), and quota appends one snapshot per run.

### Parsing rules

- Totals come from `session.shutdown`. Credits = `totalNanoAiu` / 1e9; one real session's tokens reproduce this exactly at $0.01 per credit.
- Resumed sessions use their **last** shutdown. The Copilot CLI's event schema (1.0.80 and 1.0.125) describes the totals as accumulated over the session. No resumed session was available to confirm it.
- Sessions without a shutdown are kept as incomplete, listed, and left out of efficiency ratios.
- Unknown event types and malformed lines are skipped and counted, not fatal.
- **Never store or export prompts, responses or tool content.**
- Skip billing on business/enterprise plans, with the reason recorded.

### HTML report

```
Copilot metrics: <login>          generated <time>
Coverage: 5 of 7 CLI sessions complete, Jul 2 - Aug 22; billing: not available on this seat
[credits/session] [lines changed/credit] [cache read share] [output tokens/credit]
Model comparison      credits, tokens, lines, API time, sessions per model
Sessions over time    credits and lines changed
Session table         sortable; most expensive first
Credit budget         used vs allowance, trend from snapshots
Billing               only when data exists
Notes                 what each source covers; lines changed measure volume, not quality
```

Lines changed are recorded per session, not per model, so the model table credits lines only for single-model sessions and says so. Empty sections explain what is missing. Escape all values written into HTML. Use the `dataviz` skill before writing chart code, with light and dark themes.

### CSV

One file per dataset in `--out`: `sessions.csv`, `session_models.csv`, `quota_snapshots.csv`, and `billing_daily.csv` when there is data. HTML goes to `report.html`. Outputs contain project names, so `output/` and `*.duckdb` go in `.gitignore`.

## Steps

1. Create branch `eschwabe/personal-metrics-redesign`; save this design to `docs/superpowers/specs/2026-12-22-personal-copilot-metrics-design.md`.
2. Package skeleton, `auth.py` and `store.py`, tests first.
3. CLI log source, including the resumed-session check.
4. Quota and billing sources with mocked responses.
5. CSV export, then the HTML report.
6. Remove BigQuery code; rewrite README (install, token options, sources and limits, privacy, a daily cron/launchd example for quota history).
7. Verify, commit, push, and open a **draft** PR.

`.env.example` is off limits under the permission rules, so it stays untouched; it will be obsolete and the user can delete it. No scheduled job gets installed. No `LICENSE` is added; the README's reference to a missing one is removed.

## Verification

- `uv run pytest`: token order, token never in output, rerun gives the same row counts, incomplete/malformed/resumed sessions, enterprise skip, missing scope, API failure with other sources still working, HTML escaping, empty database.
- Real run on this Mac: `uv run copilot-metrics`, then compare session count and credits with the raw logs and the quota figure with `gh api /copilot_internal/user`. Run it twice to confirm there are no duplicates.
- Search the database, CSVs and HTML for text from a known prompt and for the token; expect no matches.
- Open `report.html` in a browser, in light and dark, and check the layout and coverage note.
- **Can't be checked live:** the billing source, because this account has no self-paid plan. It gets tested only against responses built from GitHub's documented schema, and the README and PR will say so.
