import os

import psycopg
import pytest

from shaderoute.db import connect

pytestmark = pytest.mark.skipif(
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
