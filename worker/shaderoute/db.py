from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

import psycopg


def connect() -> psycopg.Connection:
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "postgres"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "shaderoute"),
        user=os.environ.get("DB_USER", "shaderoute_admin"),
        password=os.environ["DB_PASSWORD"],
        sslmode=os.environ.get("DB_SSLMODE", "prefer"),
        connect_timeout=10,
    )


@contextmanager
def pipeline_run(job: str) -> Iterator[dict[str, int | None]]:
    started = datetime.now(timezone.utc)
    with connect() as connection:
        run_id = connection.execute(
            "INSERT INTO pipeline_runs(job, started_at, status) VALUES (%s, %s, 'running') RETURNING run_id",
            (job, started),
        ).fetchone()[0]
    result: dict[str, int | None] = {"rows": None}
    try:
        yield result
    except Exception as exc:
        with connect() as connection:
            connection.execute(
                "UPDATE pipeline_runs SET finished_at=%s, status='failure', message=%s WHERE run_id=%s",
                (datetime.now(timezone.utc), str(exc)[:2000], run_id),
            )
        raise
    else:
        with connect() as connection:
            connection.execute(
                "UPDATE pipeline_runs SET finished_at=%s, status='success', rows=%s WHERE run_id=%s",
                (datetime.now(timezone.utc), result["rows"], run_id),
            )
