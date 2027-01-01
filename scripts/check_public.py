#!/usr/bin/env python3
"""Check actual anonymous panel data, not merely the public HTML shell."""

import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://gowthamb1711.grafana.net"
PUBLIC_PATH = "/api/public/dashboards/054a7ba9ad22437ca28d13b9cc27ce68"
BODY = {
    "intervalMs": 60000, "maxDataPoints": 10000,
    "timeRange": {
        "from": "1779301800000", "to": "1779388200000", "timezone": "Asia/Kolkata",
    },
}


def request(path, body=None):
    req = Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=60) as response:
            data = response.read(10_000_001)
    except HTTPError as error:
        raise RuntimeError(f"Public API HTTP {error.code}; no authentication fallback or retry") from None
    except URLError:
        raise RuntimeError("Public API transport failure; inspect Grafana/Neon availability") from None
    if len(data) > 10_000_000:
        raise RuntimeError("Public response exceeded the 10 MB safety bound")
    return json.loads(data)


def result_rows(response):
    results = response.get("results")
    if not isinstance(results, dict) or not results:
        raise ValueError("Public query returned no results")
    rows = 0
    for result in results.values():
        if result.get("error") or result.get("status", 200) >= 400:
            raise ValueError("Public datasource query reported an error")
        count = sum(len(frame["data"]["values"][0]) for frame in result.get("frames", [])
                    if frame.get("data", {}).get("values"))
        if count == 0:
            raise ValueError("Public datasource returned empty data")
        rows += count
    return rows


def check():
    dashboard = request(PUBLIC_PATH)["dashboard"]
    if dashboard["uid"] != "shaderoute-public" or dashboard["refresh"] != "":
        raise ValueError("Wrong public dashboard or automatic refresh is enabled")
    if len(dashboard["panels"]) != 14:
        raise ValueError("Expected all 14 public panels")
    required = {20: "geomap", 11: "barchart", 2: "table", 3: "table"}
    panel_types = {panel["id"]: panel["type"] for panel in dashboard["panels"]}
    if any(panel_types.get(panel_id) != kind for panel_id, kind in required.items()):
        raise ValueError("Public map, hero chart and both recommendation panels must be present")
    checked = 0
    for panel in dashboard["panels"]:
        if panel["type"] == "text":
            continue
        rows = result_rows(request(f"{PUBLIC_PATH}/panels/{panel['id']}/query", BODY))
        if panel["type"] == "geomap" and rows != 2943:
            raise ValueError("Public map must retain all 2943 pinned model samples")
        print(f"PASS public panel {panel['id']}: {rows} rows")
        checked += 1
    if checked != 13:
        raise ValueError("Expected 13 populated query panels")
    print("PASS public datasource: 13/13 populated query panels; auto-refresh OFF")


if __name__ == "__main__":
    try:
        check()
    except (RuntimeError, ValueError, KeyError, TypeError) as error:
        print(f"::error::Public health check failed: {error}", file=sys.stderr)
        sys.exit(1)
