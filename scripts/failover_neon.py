#!/usr/bin/env python3
"""Preflight a prepared Neon target, then switch the existing personal datasource once."""

import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import psycopg

from check_public import BODY, PUBLIC_PATH, request, result_rows
from migrate_neon import connection_details, read_settings, standby_details

BASE = "https://gowthamb1711.grafana.net"
UID = "fg90un5lo1iiof"


class UnknownWriteError(ValueError):
    pass


def api(settings, path, body=None):
    if settings.get("GRAFANA_CLOUD_URL") != BASE or not settings.get("GRAFANA_CLOUD_TOKEN"):
        raise ValueError("A personal Grafana URL and service token are required in ignored .env")
    req = Request(
        BASE + path, data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + settings["GRAFANA_CLOUD_TOKEN"],
                 "Content-Type": "application/json"},
        method="PUT" if body is not None else "GET",
    )
    try:
        with urlopen(req, timeout=20) as response:
            return json.load(response)
    except HTTPError as error:
        raise ValueError(f"Grafana HTTP {error.code}; stop, do not switch clients or replay writes") from None
    except (URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
        message = "Grafana transport/response failure; inspect saved state, no replay"
        if body is not None:
            raise UnknownWriteError(message) from None
        raise ValueError(message) from None


def change(target, apply=False):
    settings = read_settings()
    details = standby_details(settings) if target == "standby" else connection_details(
        settings.get("NEON_DATABASE_URL", ""))
    name = "NEON_STANDBY_GRAFANA_PASSWORD" if target == "standby" else "NEON_GRAFANA_PASSWORD"
    if not settings.get(name):
        raise ValueError("Prepared target reader password is missing; do not use the owner password")
    reader = {**details, "user": "shaderoute_reader", "password": settings[name],
              "connect_timeout": 30}
    with psycopg.connect(**reader) as connection:
        if not connection.pgconn.ssl_in_use:
            raise ValueError("Target reader connection is not encrypted")
        # Neon pooling rejects startup options; bound queries inside the transaction.
        connection.execute("SET LOCAL statement_timeout = '10s'")
        counts = connection.execute(
            "SELECT (SELECT count(*) FROM routes), (SELECT count(*) FROM route_points),"
            " (SELECT count(*) FROM route_hour_summary WHERE scenario='summer_replay'"
            " AND date=DATE '2026-05-21'),"
            " has_table_privilege(current_user,'routes','INSERT'),"
            " has_schema_privilege(current_user,'public','CREATE')",
        ).fetchone()
        if counts != (8, 2943, 104, False, False):
            raise ValueError("Target data or restricted reader privileges failed preflight")
    current = api(settings, f"/api/datasources/uid/{UID}")
    if current.get("uid") != UID or current.get("name") != "shaderoute-postgres":
        raise ValueError("Refusing to modify another datasource")
    if api(settings, "/api/dashboards/uid/shaderoute-main")["meta"]["folderUid"] != "shaderoute":
        raise ValueError("ShadeRoute folder guard failed")
    body = {key: current[key] for key in
            ("name", "type", "access", "isDefault", "jsonData") if key in current}
    body.update(url=f"{details['host']}:{details['port']}", user="shaderoute_reader",
                database="shaderoute", secureJsonData={"password": settings[name]})
    body["jsonData"] = {**body.get("jsonData", {}), "database": "shaderoute",
                        "sslmode": "require", "pdcEnabled": False,
                        "secureSocksDSProxyEnabled": False}
    body["jsonData"].pop("secureSocksDSProxyUsername", None)
    print(f"PASS prepared {target}: TLS, full replay and restricted reader")
    print(f"Proposed: {UID}, {body['url']}, shaderoute_reader, SSL require; public URL unchanged")
    if not apply:
        print("DRY RUN: no Grafana write; use --apply after reviewing the target")
        return
    try:
        api(settings, f"/api/datasources/uid/{UID}", body)
    except UnknownWriteError:
        saved = api(settings, f"/api/datasources/uid/{UID}")
        matches = saved.get("url") == body["url"] and saved.get("user") == "shaderoute_reader"
        raise UnknownWriteError(f"PUT acknowledgement unknown; safe readback target match={matches}. "
                                "Reconcile health before another deliberate write") from None
    saved = api(settings, f"/api/datasources/uid/{UID}")
    if (saved["url"] != body["url"] or saved["user"] != "shaderoute_reader"
            or saved["jsonData"].get("sslmode") != "require"
            or saved["jsonData"].get("secureSocksDSProxyEnabled")):
        raise ValueError("Saved datasource differs from requested target; reconcile without replay")
    if api(settings, f"/api/datasources/uid/{UID}/health").get("status") != "OK":
        raise ValueError("Saved target health failed; inspect before a deliberate rollback")
    result_rows(request(f"{PUBLIC_PATH}/panels/1/query", BODY))
    print("PASS saved datasource health OK and unchanged anonymous public link returns data")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("primary", "standby"))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        change(args.target, args.apply)
    except (ValueError, RuntimeError, KeyError, OSError, psycopg.Error) as error:
        if isinstance(error, psycopg.Error):
            message = f"Target database preflight failed ({type(error).__name__}): {error}"
            for key, value in read_settings().items():
                if value and any(word in key for word in ("PASSWORD", "TOKEN", "URL")):
                    message = message.replace(value, "[REDACTED]")
        else:
            message = str(error)
        print(f"FAIL {message}; no automatic write replay", file=sys.stderr)
        sys.exit(1)
