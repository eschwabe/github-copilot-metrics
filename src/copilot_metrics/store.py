"""DuckDB storage."""
from contextlib import contextmanager
from pathlib import Path

import duckdb

SCHEMA = """
CREATE TABLE IF NOT EXISTS quota_snapshots (
    taken_at TIMESTAMP, login VARCHAR, plan VARCHAR, quota_id VARCHAR,
    unlimited BOOLEAN, used DOUBLE, allowance DOUBLE, reset_date DATE
);
CREATE TABLE IF NOT EXISTS cli_sessions (
    session_id VARCHAR PRIMARY KEY, started_at TIMESTAMP, project VARCHAR,
    complete BOOLEAN, shutdowns INTEGER, credits DOUBLE, api_ms BIGINT,
    lines_added BIGINT, lines_removed BIGINT, files_changed BIGINT
);
CREATE TABLE IF NOT EXISTS cli_session_models (
    session_id VARCHAR, model VARCHAR, requests BIGINT, input_tokens BIGINT,
    output_tokens BIGINT, cache_read_tokens BIGINT, cache_write_tokens BIGINT,
    reasoning_tokens BIGINT, credits DOUBLE
);
CREATE TABLE IF NOT EXISTS billing_daily (
    day DATE, login VARCHAR, product VARCHAR, sku VARCHAR, model VARCHAR, unit_type VARCHAR,
    price_per_unit DOUBLE, gross_quantity DOUBLE, gross_amount DOUBLE,
    discount_quantity DOUBLE, discount_amount DOUBLE, net_quantity DOUBLE, net_amount DOUBLE,
    input_tokens BIGINT, output_tokens BIGINT, cache_read_tokens BIGINT, cache_write_tokens BIGINT
);
CREATE TABLE IF NOT EXISTS source_runs (
    source VARCHAR, ran_at TIMESTAMP, status VARCHAR, reason VARCHAR
);
"""


class Store:
    def __init__(self, path):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = duckdb.connect(str(path))
        self.db.execute(SCHEMA)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    @contextmanager
    def _transaction(self):
        self.db.execute("BEGIN")
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def _insert(self, table, rows):
        """Insert dict rows. Table and column names always come from this package."""
        for row in rows:
            marks = ", ".join("?" * len(row))
            self.db.execute(
                f"INSERT INTO {table} ({', '.join(row)}) VALUES ({marks})", list(row.values()))

    def query(self, sql, params=()):
        cursor = self.db.execute(sql, list(params))
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]

    def add_quota(self, rows):
        with self._transaction():
            self._insert("quota_snapshots", rows)

    def replace_sessions(self, sessions):
        """Replace each given session; sessions whose logs are gone stay in the database."""
        with self._transaction():
            for session in sessions:
                session = dict(session)
                models = session.pop("models")
                key = [session["session_id"]]
                self.db.execute("DELETE FROM cli_session_models WHERE session_id = ?", key)
                self.db.execute(
                    "INSERT OR REPLACE INTO cli_sessions "
                    f"({', '.join(session)}) VALUES ({', '.join('?' * len(session))})",
                    list(session.values()))
                self._insert("cli_session_models", [{"session_id": key[0], **m} for m in models])

    def replace_billing(self, login, days):
        """Replace whole days of one account's billing; days maps date -> rows."""
        with self._transaction():
            for day, rows in days.items():
                self.db.execute("DELETE FROM billing_daily WHERE day = ? AND login = ?", [day, login])
                self._insert("billing_daily", [{"day": day, "login": login, **r} for r in rows])

    def add_run(self, source, ran_at, status, reason):
        self._insert("source_runs", [
            {"source": source, "ran_at": ran_at, "status": status, "reason": reason}])
