#!/usr/bin/env python3
"""Focused hosting regressions; run in the existing worker image with /project mounted."""

import json
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from check_public import BODY, PUBLIC_PATH, check, request, result_rows
from failover_neon import BASE, UnknownWriteError, api, change
from migrate_neon import NEON_HOSTS, standby_details
from validate_dashboards import public_query_regressions, validate_rows, validate_shape


class HostingTests(unittest.TestCase):
    def test_public_practical_decisions_reject_twilight_and_reversed_exposure(self):
        path = Path(__file__).resolve().parents[1] / "grafana/dashboards/shaderoute-public.json"
        panel = next(p for p in json.loads(path.read_text())["panels"] if p["id"] == 2)
        valid = {"Best (IST)": "08:00", "Avoid (IST)": "17:00",
                 "Best sun min": 2.0, "Avoid sun min": 8.0}
        validate_rows(panel, [valid] * 4, "public")
        for change in ({"Best (IST)": "06:00"}, {"Avoid (IST)": "18:00"},
                       {"Best sun min": 9.0}):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                validate_rows(panel, [{**valid, **change}] * 4, "public")

    def test_public_sql_oracles_reject_rounded_subminute_detour(self):
        path = Path(__file__).resolve().parents[1] / "grafana/dashboards/shaderoute-public.json"
        dashboard = json.loads(path.read_text())
        results = [
            [{"Decision": "No detour needed"}] * 4,
            [{"Decision": "Shade-preferring"}] * 4,
            [{"Best (IST)": "08:00", "Avoid (IST)": "17:00"}] * 4,
        ]
        with patch("builtins.print"):
            execute = Mock(side_effect=results)
            public_query_regressions(dashboard, execute)
            self.assertEqual(execute.call_count, 3)
        with self.assertRaisesRegex(AssertionError, "unrounded"):
            public_query_regressions(dashboard, lambda sql: [{"Decision": "Shade-preferring"}] * 4)

    def test_public_critical_panels_cannot_be_replaced_by_other_populated_panels(self):
        path = Path(__file__).resolve().parents[1] / "grafana/dashboards/shaderoute-public.json"
        for panel_id in (20, 11, 2, 3):
            dashboard = json.loads(path.read_text())
            next(panel for panel in dashboard["panels"] if panel["id"] == panel_id)["id"] = 99
            with self.subTest(panel_id=panel_id):
                with patch("check_public.request", return_value={"dashboard": dashboard}) as public:
                    with self.assertRaisesRegex(ValueError, "map, hero chart"):
                        check()
                    public.assert_called_once_with(PUBLIC_PATH)

    def test_public_queries_do_not_send_available_service_credentials(self):
        with patch.dict(os.environ, {"GRAFANA_CLOUD_TOKEN": "test-private-token"}):
            with patch("check_public.urlopen") as opened:
                opened.return_value.__enter__.return_value.read.return_value = b"{}"
                request(f"{PUBLIC_PATH}/panels/20/query", BODY)
                req = opened.call_args.args[0]
                self.assertFalse(req.has_header("Authorization"))
                self.assertFalse(req.has_header("Cookie"))
                self.assertEqual(json.loads(req.data), BODY)

    def test_switch_uses_reader_secret_and_reads_back_unknown_writes_without_replay(self):
        host = next(iter(NEON_HOSTS))
        settings = {
            "NEON_DATABASE_URL": f"postgresql://owner:test-owner-password@{host}/shaderoute",
            "NEON_GRAFANA_PASSWORD": "test-reader-password",
        }
        saved = {"url": f"{host}:5432", "user": "shaderoute_reader",
                 "jsonData": {"sslmode": "require", "secureSocksDSProxyEnabled": False}}
        for unknown in (False, True):
            with self.subTest(unknown=unknown):
                responses = [
                    {"uid": "fg90un5lo1iiof", "name": "shaderoute-postgres"},
                    {"meta": {"folderUid": "shaderoute"}},
                    UnknownWriteError("timeout") if unknown else {},
                    saved, {"status": "OK"},
                ]
                with patch("failover_neon.read_settings", return_value=settings):
                    with patch("failover_neon.psycopg.connect") as connect:
                        connection = connect.return_value.__enter__.return_value
                        connection.pgconn.ssl_in_use = True
                        connection.execute.return_value.fetchone.return_value = (8, 2943, 104, False, False)
                        with patch("failover_neon.api", side_effect=responses) as remote:
                            with patch("failover_neon.request", return_value={
                                "results": {"A": {"frames": [{"data": {"values": [[1]]}}]}}},
                            ) as public:
                                if unknown:
                                    with self.assertRaises(UnknownWriteError):
                                        change("primary", apply=True)
                                    public.assert_not_called()
                                else:
                                    change("primary", apply=True)
                                    public.assert_called_once()
                                body = remote.call_args_list[2].args[2]
                                self.assertEqual(body["secureJsonData"], {"password": "test-reader-password"})
                                self.assertEqual(remote.call_count, 4 if unknown else 5)

    def test_public_auto_refresh_drift_is_rejected_before_publication(self):
        path = Path(__file__).resolve().parents[1] / "grafana/dashboards/shaderoute-public.json"
        dashboard = json.loads(path.read_text())
        dashboard["refresh"] = "1h"
        with self.assertRaises(AssertionError):
            validate_shape(dashboard)

    def test_pooled_preflight_sets_transaction_timeout_not_startup_options(self):
        host = next(iter(NEON_HOSTS))
        settings = {
            "NEON_DATABASE_URL": f"postgresql://owner:test-password@{host}/shaderoute",
            "NEON_GRAFANA_PASSWORD": "test-reader-password",
        }
        with patch("failover_neon.read_settings", return_value=settings):
            with patch("failover_neon.psycopg.connect") as connect:
                connection = connect.return_value.__enter__.return_value
                connection.pgconn.ssl_in_use = True
                connection.execute.return_value.fetchone.return_value = (8, 2943, 104, False, False)
                with patch("failover_neon.api", side_effect=[
                    {"uid": "fg90un5lo1iiof", "name": "shaderoute-postgres"},
                    {"meta": {"folderUid": "shaderoute"}},
                ]):
                    change("primary")
                self.assertNotIn("options", connect.call_args.kwargs)
                connection.execute.assert_any_call("SET LOCAL statement_timeout = '10s'")

    def test_public_error_or_empty_frame_is_not_a_successful_health_check(self):
        for result in ({}, {"results": {}}, {"results": {"A": {"error": "failed"}}},
                       {"results": {"A": {"frames": []}}},
                       {"results": {"A": {"frames": [{"data": {"values": [[]]}}]}}}):
            with self.subTest(result=result), self.assertRaises(ValueError):
                result_rows(result)
        self.assertEqual(result_rows({
            "results": {"A": {"frames": [{"data": {"values": [[1], ["data"]]}}]}}},
        ), 1)

    def test_standby_cannot_be_primary_or_an_unverified_host(self):
        primary = next(iter(NEON_HOSTS))
        for expected, actual in ((primary, primary),
                                 ("ep-test.neon.tech", "ep-other.neon.tech"),
                                 ("ep-test.neon.tech.bad", "ep-test.neon.tech.bad")):
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                standby_details({
                    "NEON_STANDBY_HOST": expected,
                    "NEON_STANDBY_DATABASE_URL": f"postgresql://owner:test-password@{actual}/shaderoute",
                })

    def test_failover_denial_or_unknown_write_is_never_replayed(self):
        settings = {"GRAFANA_CLOUD_URL": BASE, "GRAFANA_CLOUD_TOKEN": "test-token"}
        for error in (HTTPError(BASE, 403, "denied", {}, None), URLError("timeout")):
            with self.subTest(error=type(error).__name__):
                with patch("failover_neon.urlopen", side_effect=error) as opened:
                    with self.assertRaises(ValueError):
                        api(settings, "/api/datasources/uid/test", {"name": "test"})
                    self.assertEqual(opened.call_count, 1)

    def test_failover_refuses_nonpersonal_stack_before_any_network_request(self):
        with patch("failover_neon.urlopen") as opened:
            with self.assertRaises(ValueError):
                api({"GRAFANA_CLOUD_URL": "https://other.grafana.net",
                     "GRAFANA_CLOUD_TOKEN": "test-token"}, "/api/datasources")
            opened.assert_not_called()

    def test_missing_standby_password_never_falls_back_to_owner_credentials(self):
        settings = {
            "NEON_STANDBY_HOST": "ep-test.neon.tech",
            "NEON_STANDBY_DATABASE_URL": "postgresql://owner:test-password@ep-test.neon.tech/shaderoute",
        }
        with patch("failover_neon.read_settings", return_value=settings):
            with patch("failover_neon.psycopg.connect") as connect:
                with self.assertRaises(ValueError):
                    change("standby", apply=True)
                connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
