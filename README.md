# Copilot Metrics

Collects your own GitHub Copilot usage into a local DuckDB database, then writes CSV files and a self-contained HTML report. The report focuses on output and efficiency: credits, tokens, cache use and lines changed, by session and model.

## Quick start

You need [uv](https://docs.astral.sh/uv/) and, for the GitHub sources, the [GitHub CLI](https://cli.github.com/) signed in with `gh auth login`.

```bash
git clone https://github.com/eschwabe/github-copilot-metrics.git
cd github-copilot-metrics
uv run copilot-metrics
open output/report.html   # macOS
```

## Usage

```
copilot-metrics [run|collect|report] [options]
```

`run` (the default) collects and then reports. `collect` only updates the database, and `report` only rewrites the output files.

| Option | Default | |
|---|---|---|
| `--token` | see below | GitHub token |
| `--db` | `~/.local/share/copilot-metrics/metrics.duckdb` | Database file |
| `--out` | `./output` | Folder for CSV and HTML files |
| `--since` | 30 days ago | First day of billing data to fetch, up to 24 months back |
| `--copilot-home` | `~/.copilot` | Copilot CLI folder |

The exit code is 1 if any source failed. The other sources are still collected.

### Token

The first one found is used: `--token`, `COPILOT_METRICS_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN`, then `gh auth token`. The tool never saves or prints it. Avoid `--token` on shared computers, because it ends up in your shell history.

## What it can collect

| Source | Provides | Limits |
|---|---|---|
| Copilot CLI logs | Credits, tokens, cache use, lines changed and API time per session | Only CLI sessions on this computer |
| Copilot allowance | Credits used this month across all Copilot use | Undocumented GitHub endpoint that may change; no history, so the trend builds up from your own runs |
| [AI credit billing](https://docs.github.com/en/rest/billing/usage) | Daily credits, cost and tokens by model | Only plans you pay for yourself, not Business or Enterprise seats; token counts start around December 1, 2026 |

Billing needs the `user` scope. To add it to your `gh` token:

```bash
gh auth refresh -h github.com -s user
```

GitHub's [Copilot usage metrics API](https://docs.github.com/en/rest/copilot/copilot-usage-metrics) has more detail, such as acceptance rates, but it is limited to organization and enterprise owners and people they authorize.

The billing source has been tested only against responses built from GitHub's documentation, not a live paid plan.

## Output

- `report.html`
- `sessions.csv`, `session_models.csv`, `quota_snapshots.csv`
- `billing_daily.csv`, when there is billing data

You can also query the database directly:

```bash
duckdb ~/.local/share/copilot-metrics/metrics.duckdb "SELECT * FROM cli_sessions"
```

## Privacy

Everything stays on your computer; the only network requests go to `api.github.com`. Prompts, responses and tool output are never saved. The database, CSV files and report do contain your GitHub username and project names, so check them before sharing.

## Run it daily

GitHub gives no allowance history, so a daily run builds the trend. For example, with `crontab -e`:

```
0 9 * * * cd /path/to/github-copilot-metrics && /path/to/uv run copilot-metrics
```

Cron has a short `PATH`, so it may not find `gh`. If the GitHub sources are skipped, add a line such as `PATH=/opt/homebrew/bin:/usr/bin:/bin` above the entry.

## Development

```bash
uv run pytest
```

## License

[MIT](LICENSE)
