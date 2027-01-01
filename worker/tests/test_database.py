import os
from unittest.mock import patch

import psycopg
import pytest

from shaderoute.db import connect

@pytest.mark.skipif(
    os.environ.get("SHADEROUTE_INTEGRATION") != "1", reason="requires initialized PostGIS"
)
def test_grafana_reader_can_read_but_cannot_write():
    with connect() as connection:
        connection.execute("SET ROLE shaderoute_reader")
        assert connection.execute("SELECT count(*) FROM routes").fetchone()[0] == 8
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            connection.execute("INSERT INTO coverage(metric,value) VALUES ('permission_probe',0)")
        connection.rollback()
    with connect() as connection:
        assert connection.execute(
            "SELECT count(*) FROM coverage WHERE metric='permission_probe'"
        ).fetchone()[0] == 0


@pytest.mark.parametrize("mode", [None, "require"])
def test_database_connection_preserves_local_default_and_requires_hosted_tls(monkeypatch, mode):
    monkeypatch.setenv("DB_PASSWORD", "test-password")
    if mode is None:
        monkeypatch.delenv("DB_SSLMODE", raising=False)
    else:
        monkeypatch.setenv("DB_SSLMODE", mode)
    with patch("shaderoute.db.psycopg.connect") as connection:
        connect()
    assert connection.call_args.kwargs["sslmode"] == (mode or "prefer")
    assert connection.call_args.kwargs["connect_timeout"] == 10
