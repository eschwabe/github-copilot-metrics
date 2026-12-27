# AGENTS.md

Guidance for coding agents working in this repository.

## Overview

`copilot-metrics` collects one person's GitHub Copilot usage into a local DuckDB file, then writes CSV files and a self-contained HTML report. It needs Python 3.10 or later and uses [uv](https://docs.astral.sh/uv/).

## Commands

```bash
uv run pytest                          # all tests; they run offline
uv run pytest tests/test_report.py     # one file
```

A real run, `uv run copilot-metrics`, reads the user's `~/.copilot` logs and calls the GitHub API with their token, even when `--db` and `--out` point elsewhere. Use the tests to check changes, and ask before doing a real run.

## Layout

- `src/copilot_metrics/cli.py`: arguments and the collect, then report flow.
- `src/copilot_metrics/sources/`: one module per source: `cli_sessions` (local Copilot CLI logs), `quota` and `billing` (GitHub API).
- `src/copilot_metrics/store.py`: DuckDB schema and all SQL writes.
- `src/copilot_metrics/report.py`: HTML report, with charts drawn as inline SVG.
- `src/copilot_metrics/export.py`: CSV files.
- `src/copilot_metrics/github.py`, `auth.py`: API client and token lookup.

## Conventions

- Sources run independently. One that fails is recorded and the others still run; the exit code is then 1.
- Never save or print the token, or any prompt, response or tool output from the logs. Tests check for this.
- Tests must not reach the network, `gh` or real tokens. The `isolated` fixture in `tests/conftest.py` blocks them, and the `api` fixture serves canned responses.
- `output/` and `*.duckdb` hold personal data and are gitignored. Don't commit them.

## Pitfalls

- The quota endpoint is undocumented and may change.
- The billing source has been tested only against responses built from GitHub's documentation.

Changes to `main` go through a pull request.
