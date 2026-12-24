"""CSV export."""
import csv
from pathlib import Path

DATASETS = {
    "sessions.csv": "SELECT * FROM cli_sessions ORDER BY started_at, session_id",
    "session_models.csv": "SELECT * FROM cli_session_models ORDER BY session_id, model",
    "quota_snapshots.csv": "SELECT * FROM quota_snapshots ORDER BY taken_at, quota_id",
    "billing_daily.csv": "SELECT * FROM billing_daily ORDER BY day, product, sku, model",
}


def write_csvs(store, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, sql in DATASETS.items():
        cursor = store.db.execute(sql)
        header = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        if name == "billing_daily.csv" and not rows:
            continue
        with open(out / name, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(header)
            writer.writerows(rows)
        written.append(out / name)
    return written
