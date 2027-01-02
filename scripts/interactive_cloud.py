#!/usr/bin/env python3
"""Publish only the interactive dashboard to the authorized personal stack."""
import json
import runpy
from pathlib import Path
from urllib import error, request

ROOT = Path(__file__).resolve().parents[1]
settings = dict((line.split("=", 1)[0], line.split("=", 1)[1].strip().strip("'\""))
                for line in (ROOT / ".env").read_text().splitlines()
                if "=" in line and not line.lstrip().startswith("#"))
BASE = settings.get("GRAFANA_CLOUD_URL")
TOKEN = settings.get("GRAFANA_CLOUD_TOKEN")
if BASE != "https://gowthamb1711.grafana.net" or not TOKEN:
    raise RuntimeError("Only the authorized personal ShadeRoute stack may be used")


def api(path, body=None, missing=False, method=None):
    req = request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                          headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"},
                          method=method)
    try:
        with request.urlopen(req, timeout=120) as response:
            return json.load(response)
    except error.HTTPError as exc:
        if missing and exc.code == 404:
            return None
        raise RuntimeError(f"Personal Grafana HTTP {exc.code} at {path}; inspect before retrying writes") from None


def publish():
    source = json.loads((ROOT / "grafana/dashboards/shaderoute-interactive.json").read_text())
    assert source["uid"] == "shaderoute-interactive"
    assert source["refresh"] == ""
    assert [v["name"] for v in source["templating"]["list"]] == ["start", "end"]
    for i, first in enumerate(source["panels"]):
        for second in source["panels"][i + 1:]:
            a, b = first["gridPos"], second["gridPos"]
            assert not (a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
                        and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]), "Overlapping panels"
    assert api("/api/datasources/uid/fg90un5lo1iiof/health")["status"] == "OK"
    plugins = {p["id"] for p in api("/api/plugins") if p.get("enabled")}
    assert {"canvas", "volkovlabs-echarts-panel"}.issubset(plugins), "Required enabled plugins unavailable"
    backups = {uid: api("/api/dashboards/uid/" + uid)["dashboard"] for uid in
               ("shaderoute-main", "shaderoute-health", "shaderoute-public", "shaderoute-same-walk")}
    existing = api("/api/dashboards/uid/shaderoute-interactive", missing=True)
    if existing:
        assert existing["meta"]["folderUid"] == "shaderoute"
    api("/api/dashboards/db", {"dashboard": source, "folderUid": "shaderoute", "overwrite": bool(existing)})
    saved = api("/api/dashboards/uid/shaderoute-interactive")
    assert saved["meta"]["folderUid"] == "shaderoute"
    validator = runpy.run_path(str(ROOT / "scripts/validate_dashboards.py"))
    validator["require_parity"](source, saved["dashboard"], "interactive")
    for uid, original in backups.items():
        assert api("/api/dashboards/uid/" + uid)["dashboard"] == original, f"Backup changed: {uid}"
    print("PASS source/cloud parity; all four backup dashboards unchanged")
    print(BASE + saved["meta"]["url"])


if __name__ == "__main__":
    publish()
