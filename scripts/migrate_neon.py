#!/usr/bin/env python3
"""Copy the ShadeRoute database transactionally; run inside the worker container."""

import argparse
import hashlib
import os
from pathlib import Path
import secrets
import sys
from urllib.parse import unquote, urlsplit

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
TABLE_KEYS = {
    "routes": ("route_id",),
    "route_points": ("route_id", "seq"),
    "weather_hourly": ("scenario", "ts"),
    "route_hour_summary": ("route_id", "scenario", "date", "hour_local"),
    "point_shade": ("route_id", "seq", "scenario", "date", "hour_local"),
    "sources": ("name",),
    "coverage": ("metric",),
    "pipeline_runs": ("run_id",),
}
NEON_HOSTS = {
    "ep-rough-sky-br25sp1g-pooler.c-6.ap-southeast-1.aws.neon.tech",
    "ep-rough-sky-br25sp1g.c-6.ap-southeast-1.aws.neon.tech",
}
MUTABLE_TABLES = ("weather_hourly", "route_hour_summary", "point_shade", "sources", "pipeline_runs")


def connection_details(uri, allowed_hosts=None):
    parsed = urlsplit(uri)
    if (parsed.scheme not in ("postgres", "postgresql")
            or parsed.hostname not in (NEON_HOSTS if allowed_hosts is None else allowed_hosts)
            or parsed.path != "/shaderoute" or not parsed.username
            or not parsed.password or "*" in parsed.password):
        raise ValueError("Expected the authorized Neon shaderoute connection, not another database")
    return {
        "host": parsed.hostname, "port": parsed.port or 5432, "dbname": "shaderoute",
        "user": unquote(parsed.username), "password": unquote(parsed.password),
        "sslmode": "require", "connect_timeout": 30,
    }


def digest_table(connection, table):
    query = sql.SQL("COPY (SELECT * FROM public.{} ORDER BY {}) TO STDOUT").format(
        sql.Identifier(table), sql.SQL(",").join(map(sql.Identifier, TABLE_KEYS[table])),
    )
    digest = hashlib.sha256()
    with connection.cursor().copy(query) as rows:
        for block in rows:
            digest.update(block)
    return digest.hexdigest()


def copy_database(source, target):
    source.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
    source.execute("SET LOCAL timezone = 'UTC'")
    target.execute("SET LOCAL timezone = 'UTC'")
    existing = target.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename = ANY(%s)",
        (list(TABLE_KEYS),),
    ).fetchall()
    if existing:
        raise ValueError("Target already has ShadeRoute tables; reconcile prior migration, never replay blindly")
    target.execute((ROOT / "db/init/001_schema.sql").read_text())
    counts = {}
    for table in TABLE_KEYS:
        counts[table] = source.execute(
            sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(table)),
        ).fetchone()[0]
        statement = sql.SQL("COPY public.{} TO STDOUT").format(sql.Identifier(table))
        incoming = sql.SQL("COPY public.{} FROM STDIN").format(sql.Identifier(table))
        with source.cursor().copy(statement) as records, target.cursor().copy(incoming) as destination:
            for block in records:
                destination.write(block)
        actual = target.execute(
            sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(table)),
        ).fetchone()[0]
        if actual != counts[table] or digest_table(source, table) != digest_table(target, table):
            raise ValueError(f"Migration count/content mismatch for {table}; transaction rolled back")
    last_value, is_called = source.execute(
        "SELECT last_value,is_called FROM public.pipeline_runs_run_id_seq",
    ).fetchone()
    target.execute("SELECT setval('public.pipeline_runs_run_id_seq',%s,%s)", (last_value, is_called))
    return counts


def read_settings():
    return dict(
        (line.split("=", 1)[0], line.split("=", 1)[1].strip().strip("'\""))
        for line in (ROOT / ".env").read_text().splitlines()
        if "=" in line and not line.lstrip().startswith("#")
    )


def standby_details(settings):
    host = settings.get("NEON_STANDBY_HOST", "")
    if not host.startswith("ep-") or not host.endswith(".neon.tech"):
        raise ValueError("Set the verified personal shaderoute-standby endpoint in NEON_STANDBY_HOST")
    details = connection_details(settings.get("NEON_STANDBY_DATABASE_URL", ""), {host})
    if host.replace("-pooler.", ".") in {
        name.replace("-pooler.", ".") for name in NEON_HOSTS
    }:
        raise ValueError("Standby must be a separate Neon project, not the production endpoint")
    return details


def save_role_passwords(standby=False):
    path = ROOT / ".env"
    settings = read_settings()
    connection_details(settings.get("NEON_DATABASE_URL", ""))
    if standby:
        standby_details(settings)
    prefix = "NEON_STANDBY" if standby else "NEON"
    additions = []
    for name in (f"{prefix}_GRAFANA_PASSWORD", f"{prefix}_REFRESH_PASSWORD"):
        if not settings.get(name):
            settings[name] = secrets.token_urlsafe(32)
            additions.append(f"{name}={settings[name]}")
    if additions:
        with path.open("a") as stream:
            stream.write("\n" + "\n".join(additions) + "\n")
        path.chmod(0o600)
    return settings


def create_roles(target, settings):
    for role, name in (("shaderoute_reader", "NEON_GRAFANA_PASSWORD"),
                       ("shaderoute_refresh", "NEON_REFRESH_PASSWORD")):
        if target.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone():
            raise ValueError(f"Hosted role {role} already exists; inspect its privileges before migration")
        target.execute(sql.SQL(
            "CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS PASSWORD {}",
        ).format(sql.Identifier(role), sql.Literal(settings[name])))
        target.execute(sql.SQL("GRANT CONNECT ON DATABASE shaderoute TO {}").format(sql.Identifier(role)))


def grant_refresh(target):
    target.execute("GRANT USAGE ON SCHEMA public TO shaderoute_refresh")
    target.execute(sql.SQL("GRANT SELECT ON {} TO shaderoute_refresh").format(
        sql.SQL(",").join(sql.Identifier("public", name) for name in TABLE_KEYS),
    ))
    target.execute(sql.SQL("GRANT INSERT, UPDATE ON {} TO shaderoute_refresh").format(
        sql.SQL(",").join(sql.Identifier("public", name) for name in MUTABLE_TABLES),
    ))
    target.execute("GRANT USAGE ON SEQUENCE public.pipeline_runs_run_id_seq TO shaderoute_refresh")
    target.execute("ALTER ROLE shaderoute_reader SET default_transaction_read_only=on")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standby", action="store_true",
                        help="Copy personal Neon production into a verified, empty standby")
    args = parser.parse_args()
    settings = save_role_passwords(args.standby)
    primary = connection_details(settings.get("NEON_DATABASE_URL", ""))
    details = standby_details(settings) if args.standby else primary
    roles = {
        "NEON_GRAFANA_PASSWORD": settings[
            "NEON_STANDBY_GRAFANA_PASSWORD" if args.standby else "NEON_GRAFANA_PASSWORD"],
        "NEON_REFRESH_PASSWORD": settings[
            "NEON_STANDBY_REFRESH_PASSWORD" if args.standby else "NEON_REFRESH_PASSWORD"],
    }
    if args.standby:
        source_connection = psycopg.connect(**primary)
    else:
        from shaderoute.db import connect
        source_connection = connect()
    with source_connection as source, psycopg.connect(**details) as target:
        if args.standby and not source.pgconn.ssl_in_use:
            raise ValueError("Neon source connection is not encrypted")
        if not target.pgconn.ssl_in_use:
            raise ValueError("Neon migration connection is not encrypted")
        if target.execute("SELECT current_database()").fetchone()[0] != "shaderoute":
            raise ValueError("Unexpected target database")
        create_roles(target, roles)
        counts = copy_database(source, target)
        grant_refresh(target)
    for role, name in (("shaderoute_reader", "NEON_GRAFANA_PASSWORD"),
                       ("shaderoute_refresh", "NEON_REFRESH_PASSWORD")):
        with psycopg.connect(**{**details, "user": role, "password": roles[name]}) as reader:
            if reader.execute("SELECT count(*) FROM routes").fetchone()[0] != counts["routes"]:
                raise ValueError(f"Hosted {role} readback mismatch")
            if reader.execute("SELECT has_table_privilege(current_user,'routes','INSERT')").fetchone()[0]:
                raise ValueError(f"Hosted {role} must not modify routes")
    for table, count in counts.items():
        print(f"PASS migrated {table}: {count} rows, identical SHA-256 content")
    print("PASS Neon TLS and restricted reader/refresh role readbacks")


if __name__ == "__main__":
    try:
        main()
    except (psycopg.Error, ValueError, OSError) as error:
        message = str(error)
        for value in os.environ.values():
            if len(value) > 8:
                message = message.replace(value, "[REDACTED]")
        path = ROOT / ".env"
        if path.exists():
            for line in path.read_text().splitlines():
                if "=" in line and any(word in line.split("=", 1)[0] for word in ("PASSWORD", "TOKEN", "URL")):
                    value = line.split("=", 1)[1].strip().strip("'\"")
                    if value:
                        message = message.replace(value, "[REDACTED]")
        print(f"FAIL Neon migration ({type(error).__name__}): {message}; reconcile before retrying",
              file=sys.stderr)
        sys.exit(1)
