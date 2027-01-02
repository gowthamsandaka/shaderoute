#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 - "${1:-personal}" <<'PY'
import json
import pathlib
import runpy
import sys
import urllib.error
import urllib.request

if sys.argv[1] != "personal":
    raise SystemExit("Refusing to publish outside the personal ShadeRoute stack")
settings = dict(
    line.split("=", 1) for line in pathlib.Path(".env").read_text().splitlines()
    if "=" in line and not line.lstrip().startswith("#")
)
base = settings.get("GRAFANA_CLOUD_URL", "").strip().strip("'\"")
token = settings.get("GRAFANA_CLOUD_TOKEN", "").strip().strip("'\"")
if base != "https://gowthamb1711.grafana.net" or not token:
    raise SystemExit("Set the personal GRAFANA_CLOUD_URL and GRAFANA_CLOUD_TOKEN in ignored .env")
validator = runpy.run_path("scripts/validate_dashboards.py")


def api(path, body=None, allow_not_found=False):
    request = urllib.request.Request(
        base + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if allow_not_found and error.code == 404:
            return None
        raise SystemExit(f"Grafana HTTP {error.code} at {path}; no automatic write replay") from None
    except urllib.error.URLError:
        raise SystemExit(f"Grafana transport failure at {path}; reconcile writes before retrying") from None


uid = validator["DATASOURCE"]["uid"]
datasource = api(f"/api/datasources/uid/{uid}")
validator["validate_frontend_datasource"](datasource, "shaderoute")
health = api(f"/api/datasources/uid/{uid}/health")
validator["require"](health.get("status") == "OK", "Cloud datasource is not healthy")
folder = api("/api/folders/shaderoute")
validator["require"](folder.get("uid") == "shaderoute", "Wrong Cloud folder")
print("PASS personal Cloud datasource: Database Connection OK")
for name in ("shaderoute-main", "shaderoute-health", "shaderoute-public"):
    dashboard = json.loads(pathlib.Path(f"grafana/dashboards/{name}.json").read_text())
    validator["require"](dashboard["uid"] == name, "Source dashboard UID mismatch")
    validator["validate_shape"](dashboard)
    existing = api(f"/api/dashboards/uid/{name}")
    validator["require"](existing["meta"]["folderUid"] == "shaderoute",
                         "Existing dashboard is not in ShadeRoute")
    validator["require_parity"](dashboard, existing["dashboard"], "Preserved backup " + name)
    print(f"PASS preserved existing Cloud dashboard: {name}")

name = "shaderoute-same-walk"
dashboard = json.loads(pathlib.Path(f"grafana/dashboards/{name}.json").read_text())
validator["require"](dashboard["uid"] == name, "Source dashboard UID mismatch")
validator["validate_shape"](dashboard)
existing = api(f"/api/dashboards/uid/{name}", allow_not_found=True)
if existing is not None:
    validator["require"](existing["meta"]["folderUid"] == "shaderoute",
                         "Refusing to overwrite a dashboard outside ShadeRoute")
if existing is not None and validator["canonical_dashboard"](existing["dashboard"]) == validator["canonical_dashboard"](dashboard):
    print(f"PASS unchanged Cloud source parity: {name}")
else:
    api("/api/dashboards/db", {
        "dashboard": dashboard,
        "folderUid": "shaderoute",
        "overwrite": existing is not None,
    })
    saved = api(f"/api/dashboards/uid/{name}")
    validator["require"](saved["meta"]["folderUid"] == "shaderoute", "Saved outside ShadeRoute")
    validator["require_parity"](dashboard, saved["dashboard"], "Cloud " + name)
    print(f"PASS saved Cloud source parity: {name} ({len(dashboard['panels'])} panels)")
PY
