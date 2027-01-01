# ShadeRoute Cloud acceptance

Verified 1 January 2027 UTC, using only the personal stack
https://gowthamb1711.grafana.net and its service-account-authenticated HTTP API.
Final datasource/share readback: 11:44 UTC (17:14 IST).

This report verifies the active **PDC** connection. The user's later Neon
migration request is in preparation and blocked on a locally saved connection
URL; it has not replaced PDC or passed the laptop-stopped test.

## Result

**Connection path A: PDC succeeded.** The running `pdc-agent` shares the Postgres
Compose network and permits only `postgres:5432`. The user completed normal PDC
setup; the earlier denied setup was not bypassed. Hosted Option B was unnecessary.

Datasource `shaderoute-postgres`, UID `fg90un5lo1iiof`:
**OK / Database Connection OK**. Database `shaderoute`, reader
`shaderoute_reader`, host `postgres:5432`, SSL disabled inside the encrypted PDC
tunnel. The existing Cloud UID was preserved; no duplicate Cloud datasource.

**Public delivery:**
https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68

Sharing readback confirmed `isEnabled=true`, `share=public`,
`timeSelectionEnabled=false` and `annotationsEnabled=false`. Only the fixed
replay is publicly shared. A fresh signed-out Chromium session verified all
14 panels on desktop and phone, at least 26 populated public panel responses,
maps/charts, the sandboxed attribution iframe and denial of private-main access.

## Panel-by-panel results

Every saved Cloud dashboard has canonical repository parity. Main query panels
passed **all 104 selections: 2 scenarios x 4 trips x 13 hours (06-18 IST)**.
Health is scenario-independent; public replay intentionally has no variables
and always uses 21 May 2026. Their queries were checked once each rather than
pretending that changing a main-dashboard scenario changes these dashboards.
Static panels passed source parity and local browser rendering; the public
static panel additionally passed actual Cloud signed-out rendering.

### Main: 16/16 PASS

| ID | Panel | Result |
|---|---|---|
| 1 | Take this route | PASS, 104 selections |
| 2 | Fastest sun | PASS, 104 selections |
| 3 | Shade sun | PASS, 104 selections |
| 10 | Best departure | PASS, 104 selections |
| 4 | Extra walk | PASS, 104 selections |
| 5 | Feels like | PASS, 104 selections |
| 6 | UV | PASS, 104 selections |
| 7 | Cloud | PASS, 104 selections |
| 8 | Weather age | PASS, 104 selections |
| 9 | Selected date | PASS, 104 selections |
| 11 | My walk at selected hour: blue shade / orange sun | PASS, 104 selections |
| 16 | When should I leave? Sun and hot-sun minutes | PASS, 104 selections |
| 12 | Two routes: the trade-off at selected hour | PASS, 104 selections |
| 13 | How we know, and what we do not | PASS, static content |
| 14 | Sources: licenses, observation dates and fetches | PASS, 104 selections |
| 15 | Coverage: missing height tags are visible | PASS, 104 selections |

### Health: 11/11 PASS

| ID | Panel | Result |
|---|---|---|
| 2 | Jobs whose latest run failed | PASS |
| 3 | Jobs whose latest run is running | PASS |
| 4 | Live weather fetch age | PASS |
| 5 | Stored route-hour summaries | PASS |
| 6 | Weather job failures: last 24h | PASS |
| 1 | Every job: latest status and last successful run | PASS |
| 7 | Weather retained: forecast / archive coverage | PASS |
| 8 | Failures: last 24 hours, including recovered retries | PASS |
| 9 | Summary completeness: 13 departure hours per route | PASS |
| 10 | Retained data counts | PASS |
| 11 | How to read pipeline health | PASS, static content |

### Public replay: 14/14 PASS

| ID | Panel | API and desktop/phone result |
|---|---|---|
| 1 | Replay date | PASS |
| 4 | Noon feels like | PASS |
| 5 | Noon cloud | PASS |
| 2 | When should I leave? Best sampled hour for every walk | PASS |
| 3 | If I must leave at noon: which route is worth the detour? | PASS |
| 11 | Panagal Park to Natesan Park: departure hours | PASS |
| 12 | Panagal Park to Valluvar Kottam: departure hours | PASS |
| 13 | Teynampet Metro to Natesan Park: departure hours | PASS |
| 14 | Teynampet Metro to Valluvar Kottam: departure hours | PASS |
| 20 | All four walks at noon: blue shade / orange direct sun | PASS |
| 21 | Every route at noon: length, shade and weather | PASS |
| 24 | How we know: an estimate, not safety advice | PASS, static iframe |
| 22 | Replay sources: dates, licenses and acquisition window | PASS |
| 23 | Coverage: building-height uncertainty | PASS |

## Reproducible evidence

```bash
cd ~/projects/shaderoute
python3 scripts/validate_dashboards.py --grafana-url http://localhost:3300 --cloud
docker compose run --rm --no-deps -T -e SHADEROUTE_INTEGRATION=1 \
  worker python -m pytest -q tests
```

Cloud reads used `GET /api/datasources/uid/fg90un5lo1iiof`,
its `/health` endpoint, the three `/api/dashboards/uid/<uid>` endpoints and
`POST /api/ds/query`. Query requests used the preceding 24-hour transport range;
SQL explicitly selects Chennai's current live day or `2026-05-21` replay.
Exact SQL and variable interpolation are in the
[source dashboards](../grafana/dashboards/) and
[validator](../scripts/validate_dashboards.py). Responses were checked for
errors, nonempty rows and panel-specific output shapes, not just HTTP 200.

For browser acceptance, set `GRAFANA_PUBLIC_URL` to the public link above and
`GRAFANA_TEST_URL` to the running local Grafana, then run `npm test` in
`tests/browser`. This run used the existing official
`mcr.microsoft.com/playwright:v1.66.1-noble` image on the Compose network.
No service token or authenticated storage was given to the browser.

| Validation | Exit code | Result |
|---|---:|---|
| Local SQL and Cloud API acceptance | 0 | 1,583 local SQL queries, 53 local frontend results, 1,583 Cloud panel queries; four Cloud trip options |
| Chromium desktop/phone and anonymous permissions | 0 | 5 passed, 0 failed |
| Real-PostGIS worker integration | 0 | 22 passed, 0 failed; 20 existing dependency deprecation warnings |
| Mocked publisher boundaries | 0 | Wrong target, HTTP 401/403, transport error and wrong folder all stop without a write or replay |

Cloud browser screenshots:
[desktop](screenshots/shaderoute-cloud-public-desktop.png),
[phone](screenshots/shaderoute-cloud-public-mobile.png),
[map](screenshots/shaderoute-cloud-public-map.png),
[phone map](screenshots/shaderoute-cloud-public-mobile-map.png),
[chart](screenshots/shaderoute-cloud-public-chart.png),
[phone chart](screenshots/shaderoute-cloud-public-mobile-chart.png).

The first browser runs identified lazy-panel traversal and Cloud's HTML iframe
as test-implementation issues. These were fixed without weakening panel counts,
query checks or the main recommendation's 10-second threshold. The final combined
run passed all five tests.

## Runtime and submission

Keep Windows awake, Ubuntu WSL, Docker, PostGIS, the worker and PDC running.
PDC is a query tunnel, not a hosted database copy. Local Grafana and Cloudflare
are not required for Cloud queries; the quick-tunnel fallback is not certified.
After restart:

```bash
cd ~/projects/shaderoute
docker compose --profile cloud up -d
```

The ignored `.env` is untracked, permissions 600, and actual environment secret
values were absent from staged/tracked files. Publication uses only
`gowthamsandaka`. Model limitations and attribution remain in the
[README](../README.md); these are exposure estimates, not measured cooling or
heat-safety advice.

The software and public demonstration are delivered, but no award entry has
been submitted. Submit the **2027 Personal** entry at
https://pretalx.com/grafanacon-2027/cfp by **11 January 2027, 11:59 p.m. EST**
(12 January, 10:29 a.m. IST), using the public link, personal GitHub repository,
screenshots and the documented model limitations.
