#!/usr/bin/env python3
"""Import the supplied v7 spec into the existing personal dashboard only."""
import json
from copy import deepcopy

import psycopg

from interactive_cloud import ROOT, BASE, api
from migrate_neon import connection_details, read_settings


def main():
    source = json.loads((ROOT / "grafana/dashboards/shaderoute-interactive-v7.json").read_text())
    assert source["metadata"]["name"] == "shaderoute-interactive"
    with psycopg.connect(**connection_details(read_settings()["NEON_DATABASE_URL"])) as connection:
        connection.execute("SET TRANSACTION READ ONLY")
        total, complete = connection.execute(
            """SELECT count(*),count(*) FILTER (WHERE fast_sun IS NOT NULL AND shade_sun IS NOT NULL)
               FROM sr_calendar""").fetchone()
        assert total > 0 and total == complete, "Calendar is not ready for dashboard import"
        assert connection.execute(
            """SELECT count(*) FROM sr_calendar WHERE start_id='node-2270331348'
               AND end_id='way-28085766' AND fast_sun IS NOT NULL AND shade_sun IS NOT NULL""").fetchone()[0] == 156
    preserved = {uid: api("/api/dashboards/uid/" + uid)["dashboard"] for uid in (
        "shaderoute-main", "shaderoute-health", "shaderoute-public", "shaderoute-same-walk",
        "shaderoute-planner-preview")}
    existing = api("/api/dashboards/uid/shaderoute-interactive")
    assert existing["meta"]["folderUid"] == "shaderoute"
    path = "/apis/dashboard.grafana.app/v2beta1/namespaces/stacks-1443997/dashboards/shaderoute-interactive"
    resource = api(path)
    assert resource["metadata"]["annotations"]["grafana.app/folder"] == "shaderoute"
    body = deepcopy(source)
    body["apiVersion"] = resource["apiVersion"]
    body["metadata"] = resource["metadata"]
    api(path, body, method="PUT")
    saved = api(path)
    for key, value in source["spec"].items():
        assert saved["spec"][key] == value, f"Imported spec differs at {key}"
    for uid, original in preserved.items():
        assert api("/api/dashboards/uid/" + uid)["dashboard"] == original, f"Preserved dashboard changed: {uid}"
    print("PASS exact v7 spec import; all five other dashboards unchanged")
    print(BASE + api("/api/dashboards/uid/shaderoute-interactive")["meta"]["url"])


if __name__ == "__main__":
    main()
