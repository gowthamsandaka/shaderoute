# ShadeRoute Cloud acceptance

Verified 1 January 2027 UTC, using only the personal stack
https://gowthamb1711.grafana.net and its service-account-authenticated HTTP API.
Latest datasource/share and stopped-stack readback: 12:57 UTC (18:27 IST).

This report verifies the active **Neon** connection. All five laptop application
services were stopped for the Cloud API and GitHub-hosted public-browser proof.
Their volumes remain preserved; nothing was deleted from the local database.

## Result

**Current path B: hosted Neon succeeded.** Path A/PDC worked first, then the user
requested laptop-independent hosting and created the personal Neon project.
The `shaderoute` database on `production` is now loaded and queried directly.
The previous PDC setup denial was not bypassed; the PDC agent is now stopped.

Datasource `shaderoute-postgres`, UID `fg90un5lo1iiof`:
**OK / Database Connection OK**. Database `shaderoute`, reader
`shaderoute_reader`, personal Neon pooled endpoint, SSL **require**, PDC disabled.
The existing Cloud UID was preserved; no duplicate Cloud datasource.

**Public delivery:**
https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68

Sharing readback confirmed `isEnabled=true`, `share=public`,
`timeSelectionEnabled=false` and `annotationsEnabled=false`. Only the fixed
replay is publicly shared. A fresh signed-out Chromium session verified all
14 panels on desktop and phone, at least 26 populated public panel responses,
maps/charts, the sandboxed attribution iframe and denial of private-main access.
This latest browser ran on GitHub's Ubuntu runner, not the laptop:
[successful hosted proof](https://github.com/gowthamsandaka/shaderoute/actions/runs/53141020450).
The browser test passed in 21.6 seconds; the whole job took 3m57s.

## Migration and refresh

All eight tables were copied from a repeatable-read snapshot in one Neon
transaction, with identical row counts and SHA-256 COPY content:

| Table | Rows at migration |
|---|---:|
| routes | 8 |
| route_points | 2,943 |
| weather_hourly | 216 |
| route_hour_summary | 312 |
| point_shade | 114,777 |
| sources | 4 |
| coverage | 12 |
| pipeline_runs | 72 |

The pipeline sequence was preserved. The target runs PostgreSQL 18 and PostGIS
3.6.4 and uses about 41 MB. The fixed replay retains 104 summaries.
Reader and refresh roles both proved encrypted client connections and no
administrator/schema/route-delete privileges; actual route-write attempts were
denied. The refresh role can insert/update only its five required tables.

The owner's URL was privately loaded from the user's local file into ignored
`.env`, permissions 600. It is never given to Grafana or GitHub. Personal
repository secrets `NEON_DB_HOST` and `NEON_DB_PASSWORD` supply only the restricted
refresh role. No token/password was printed or committed.

The [hourly workflow](../.github/workflows/refresh-neon.yml) is active on `main`,
cron `17 * * * *` UTC (minute 47 IST). It downloads the verified model artifact,
refreshes live data without rebuilding routes, tests the public replay without
login and uploads screenshots with 14-day retention. Its first
[hosted refresh](https://github.com/gowthamsandaka/shaderoute/actions/runs/53140121713)
passed in 2m50s; the full proof also passed after the laptop services were stopped.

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
python3 scripts/validate_dashboards.py --cloud-only
```

Cloud reads used `GET /api/datasources/uid/fg90un5lo1iiof`,
its `/health` endpoint, the three `/api/dashboards/uid/<uid>` endpoints and
`POST /api/ds/query`. Query requests used the preceding 24-hour transport range;
SQL explicitly selects Chennai's current live day or `2026-05-21` replay.
Exact SQL and variable interpolation are in the
[source dashboards](../grafana/dashboards/) and
[validator](../scripts/validate_dashboards.py). Responses were checked for
errors, nonempty rows and panel-specific output shapes, not just HTTP 200.

The earlier worker integration acceptance used the local source while it was
running and passed 26 tests. It does not need to be restarted for Cloud-only
acceptance. For hosted browser acceptance, set `GRAFANA_PUBLIC_URL` to the public
link above and run `npm test -- --grep "Cloud public replay"` in `tests/browser`.
The GitHub run used the official `mcr.microsoft.com/playwright:v1.66.1-noble`
image on its runner's Docker network, with no laptop application connection.
No service token or authenticated storage was given to the browser.

| Validation | Exit code | Result |
|---|---:|---|
| Cloud-only CLI, laptop stack stopped | 0 | 1,583 populated Cloud queries, 104 main selections, four Cloud trip options and source parity |
| GitHub-hosted public Chromium, laptop stack stopped | 0 | 1 passed, 0 failed; all 14 public panels on desktop/phone and private-main access denial |
| Actual Neon migration/permissions | 0 | Eight table counts/content hashes, sequence, encrypted client and limited-role readbacks |
| Real-PostGIS worker integration before stopping source | 0 | 26 passed, 0 failed; 20 existing dependency deprecation warnings |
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

The laptop no longer needs to stay on. Neon, Grafana Cloud and GitHub Actions
host the active system. Local Postgres/Grafana/worker/PDC/Cloudflare containers
were stopped for acceptance; their volumes are an optional backup.

Permanent Free Neon hosting sleeps after five idle minutes and has storage and
compute quotas (documentation checked: 1 GB/project, 100 CU-hours/project).
GitHub schedules may be delayed or disabled after prolonged inactivity.
This is laptop-independent on-demand hosting, **not a guaranteed uptime SLA or
zero-cold-start service**. Monitor refresh failures and quota use; retained daily
data grows and no automatic deletion or paid upgrade was performed.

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
