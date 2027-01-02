# ShadeRoute Cloud acceptance

## Current public presentation

The current **Same walk. Different sun.** entry is documented separately in
[the live/replay revision and comparison report](./SHADEROUTE_SAME_WALK.md):
the same public dashboard URL, 35 panels, 22 query responses per load and
60,344 decoded query-response bytes. The material below documents the
preserved original public dashboard and earlier hosting measurements.

[Public story acceptance and screenshots](./PUBLIC_STORY.md) supersede the
public presentation below: 29 panels, 23 anonymous query responses per
viewport, four map targets and 1,585 total Cloud panel queries. The historical
hardening measurements below retain their original 13-request baseline.

The latest signed-out desktop/phone run returned 635,184 decoded query bytes per
viewport and 104,163 / 104,016 compressed response-body bytes. Full HTTP
transfer was 6,876,206 desktop / 1,867,971 phone bytes, including browser
assets and map tiles. These are not Neon egress measurements. Per-panel
screenshots add no dashboard queries.

## Free-tier hardening: 1 January 2027

Access: normal personal Neon console UI and the explicitly authorized
service-token Grafana HTTP API. No Grafana Cloud MCP connector was exposed;
no employer context, credential transfer between clients or paid upgrade was used.

### Compute and actual usage

| Setting / meter | Before | After / latest observed |
|---|---:|---:|
| Production minimum | 0.25 CU | 0.25 CU |
| Production maximum | 2 CU | 0.25 CU, fixed, saved and read back |
| Idle suspension | 5 minutes | unchanged; mandatory on Free |
| Compute used since Jan 1 | 0.15 CU-hours | **0.27 CU-hours** at 14:41 UTC / 20:11 IST |
| Project storage | 75.04 MB | **75.07 MB** at the same console read |
| History | 80.74 MB | 81.38 MB; separate console meter |
| Network transfer | 35.51 MB | **38.57 MB** |

SQL reported database size **42,999,808 bytes (41.01 MiB)**, point-shade relation
size 25,542,656 bytes and 114,777 point-shade records. Project storage includes
more than this one database. Provider meters can lag; history is not added to the
database size as if it were another copy of the same measurement.

[Neon pricing](https://neon.com/pricing), checked 1 January 2027, lists permanent
Free: **100 CU-hours/project/month, 1 GB/project storage, 5 GB/project egress**,
and 20 GB account storage. Free compute sleeps after five idle minutes.

### Before/after public-load measurement

The same signed-out Chromium test walked all 14 lazy panels, desktop then mobile.
Thirteen datasource queries per load succeeded; no returned row or tooltip field
was removed. Map coordinates are rounded to seven decimal degrees, with a measured
maximum displacement **0.007644 m**. All 2,943 samples, both variants, shade states,
trip/route names, sample numbers and departure metadata remain. Map SQL is capped
at 10,000 rows; the health checker fails if the pinned 2,943 samples are not all
present. Other panels already use scalar/grouped fixed-replay results: 1-row
stats, four-trip tables, 13-hour charts, eight route rows and small source/coverage
tables. Lossy point decimation or truncating attribution would change the display.
Rendered map PNG dimensions also matched. Mean absolute RGB-channel difference
was 0.00146 desktop / 0.00373 mobile on a 0-255 scale; changed-pixel fractions were
0.303% / 0.770%, consistent with subpixel coordinate rounding rather than a
different route/shade representation.

| Complete load | Query JSON before -> after | Compressed query body before -> after | Full HTTP bytes before -> after |
|---|---:|---:|---:|
| Cold desktop | 437,501 -> 394,040 | 63,971 -> 42,662 | 5,333,957 -> 5,309,075 |
| Warm mobile reload | 437,501 -> 394,040 | 64,053 -> 42,741 | 421,514 -> 209,873 |

Query JSON decreased **9.93%**; compressed query transfer decreased **33.31%**
desktop / **33.27%** mobile. Full HTTP includes headers, scripts and map tiles;
cache/tile differences make those totals variable, so their whole difference is
**not** attributed to SQL. Two non-query requests were aborted in each run;
all datasource requests were 200 and all panels rendered. Browser compression is
Grafana-to-viewer traffic, **not a direct measurement of Neon egress**.
The current machine-readable report is
[payload metrics](./screenshots/shaderoute-cloud-public-payload.json).
An additional isolated, fresh PostgreSQL reader connection executed all 13 panel
SQL queries: incoming network bytes were **518,999 before / 477,738 after**, with
3,029 returned rows in both cases, taking 3.09 / 2.35 seconds. Counters included
TLS/DNS/TCP overhead, not packet/protocol traces or credentials. This is a direct
client fixture, not the exact Grafana driver's billed wire traffic; it supports
the conservative planning allowance below and must not be confused with the
33% browser-compression saving.

### Monthly estimates: numbers and assumptions

Planning assumptions, not billed measurements:

- 31-day month, fixed 0.25 CU; no assumed shared Grafana query cache.
- Normal traffic: 20 complete loads/day, with isolated bursts.
- Each isolated visit, refresh or health check: one minute database activity plus
  five minutes idle tail. Overlaps are ignored, conservatively for normal traffic.
  Longer queries or different traffic patterns require revising these estimates.
- Three-hour refresh: 248 runs/month, assumed **2,000,000 bytes Neon egress/run**.
  Six-hour health: 124 runs, plus one monthly keep-alive health check. Every
  isolated run is charged a wake cycle, including the five-minute idle tail.
  The six-hour workflow now visits the real anonymous desktop/mobile page:
  **two complete datasource loads/run**. Monthly keep-alive uses one anonymous
  public API load, so scheduled health traffic totals **249 loads/month**.
- Database response budget for the two anonymous viewport loads in a health
  run: **2 x 635,184 = 1,270,368 decoded query bytes**. This is measured browser
  JSON, not Neon wire egress. To preserve the previous conservative 2x viewport
  allowance, estimated egress is budgeted at **1,270,368 bytes per visit/load**;
  the separate **2,000,000 bytes/refresh run** remains a planning allowance,
  not a billed measurement. GitHub model
  downloads and Grafana/OSM assets are excluded.
- Voting: seven continuously awake days at the stated traffic, plus 24 normal
  days. Continuous activity is a worst-case compute assumption. Leaving an
  auto-refresh-OFF tab open alone does not issue repeated datasource queries.
- One-time clone, development/acceptance traffic and provider overhead are extra.
  The observed 38.57 MB meter is reported separately, not hidden in the forecast.

| Scenario | Loads/month | CU-hours/month | Estimated Neon egress/month | Free-limit assessment |
|---|---:|---:|---:|---|
| Normal, 20/day | 620 | 24.825 | 1.600 GB | below 100 CU-hours and 5 GB |
| Voting week, 500/day | 3,980 | 61.225 | **5.868 GB** | **egress may exceed 5 GB; monitor/limit traffic** |
| Voting week, 1,000/day | 7,480 | 61.225 | **10.315 GB** | **egress exceeds 5 GB** |
| Voting week, 5,000/day | 35,480 | 61.225 | **45.885 GB** | far beyond free egress |

Normal-month CU breakdown: each wake cycle is `6/60 x 0.25 = 0.025 CU-hours`.

| Wake source | Runs / visits | CU-hours/month |
|---|---:|---:|
| Anonymous visitor loads | 620 | 15.500 |
| Three-hour refresh | 248 | 6.200 |
| Six-hour health, desktop and mobile in the same run | 124 | **3.100** |
| Monthly keep-alive health | 1 | **0.025** |
| Total | 993 wake cycles | **24.825** |

The two browser loads in one health run share one continuous wake cycle, not
two five-minute idle tails. One minute of actual query activity per run remains
a planning assumption; package/image setup does not query Neon. Longer query
activity must increase the estimate. During the assumed continuously awake
voting week, health/refresh activity is included in its 42 CU-hours, not omitted
or double-counted. On the 24 normal days, health adds 2.4 CU-hours; the monthly
keep-alive adds another 0.025. All ad-hoc/manual reruns are additional traffic.

Normal compute: `(20+8+4) x 6/60 x 0.25 x 31 + 6/60 x 0.25`.
Voting compute: `7 x 24 x 0.25 + 24 x 32 x 6/60 x 0.25 + 6/60 x 0.25`.
Egress: `loads x 1,270,598 + 248 x 2,000,000 + 249 x 1,270,598` bytes.
Continuously awake for all 31 days would cost **186 CU-hours**, exceeding Free;
100 CU-hours at 0.25 CU allow 400 awake hours, not an always-warm month.

Using current relation bytes/row, 38,259 new point-shade rows/day imply about
**8.51 MB/day** or **264 MB/month**, before other tables, indexes/bloat changes,
vacuum and history behavior. Project storage would be roughly 339 MB after a
month if this simple model holds, comfortably below 1 GB but not a guarantee.
Inspect the Neon meters regularly; do not silently delete historical/replay data.
A standby has separate project quotas but is not load balancing or unlimited
capacity. Heavy voting traffic must be budgeted; no upgrade is authorized.

### Automation and acceptance

- Refresh changed to `17 */3 * * *` UTC; manual dispatch retained.
- Six-hour public health is `37 */6 * * *` UTC. It checks actual data in all
  13 query panels by opening the real public share in a fresh signed-out browser,
  on desktop and mobile. It explicitly checks the main map (panel 20, all 2,943
  rows), hero chart (11) and both recommendation tables (2 and 3). No Grafana
  service token is provided; query Authorization headers must be absent, the
  browser starts without cookies, and the private main dashboard must remain
  inaccessible. Public metadata must show auto-refresh OFF; every lazy panel
  must render without "No data". Screenshots/results are saved even on failure.
- Monthly activity commit is `43 3 1 * *` UTC; only the dated health-outcome file
  is committed. An unhealthy check still preserves activity, then fails visibly.
  Email delivery requires personal GitHub failed Actions notification preferences.
- **Standby blocked on owner project creation/private connection file.** Full-copy
  mode, restricted roles, dual-refresh gate and [failover runbook](./FAILOVER.md)
  are prepared. No full standby copy or timed failover drill is claimed.
- Eight focused mocked hosting regressions passed; primary reader/TLS/data/role
  preflight passed against actual Neon without a write. Neon pooled connections
  reject startup `statement_timeout` options; the corrected preflight sets a
  transaction-local timeout after connecting.
- All **1,583 Cloud panel queries**, **104 main selections**, canonical source
  parity and the signed-out desktop/mobile public test passed after hardening.
  All five local application containers remained stopped, volumes preserved.
- Fresh GitHub-hosted executions on hardening commit
  `eba4884074b91c1cb49031a36f789e620082523d` all succeeded:

  | Workflow | Result | Evidence |
  |---|---|---|
  | Three-hour refresh and signed-out desktop/mobile public proof | PASS, 3m44s; primary refreshed with TLS; standby explicitly skipped | [53155167512](https://github.com/gowthamsandaka/shaderoute/actions/runs/53155167512) |
  | Six-hour public datasource health | PASS; all 13 query panels populated and all 2,943 map rows present | [53155170935](https://github.com/gowthamsandaka/shaderoute/actions/runs/53155170935) |
  | Monthly activity commit | PASS; recorded successful health at 14:57:51 UTC / 20:27:51 IST | [53155174260](https://github.com/gowthamsandaka/shaderoute/actions/runs/53155174260) |
  | Worker and hosting-guard CI | PASS | [53155036250](https://github.com/gowthamsandaka/shaderoute/actions/runs/53155036250) |

  The monthly job created commit
  `ea24e37c91f04f7b32a7e9c606be5b7595278bd4`, changing only
  [last health check](./last_healthcheck.md); the local branch fast-forwarded
  to it before this evidence update. All three operational workflows were read
  back as **active**. These runs were manually dispatched: automatic scheduled
  firing has not yet been observed. The monthly activity commit mitigates the
  60-day inactivity rule; GitHub scheduling and email delivery are not guaranteed.
  The owner-created standby project/private file remains absent, so full standby
  acceptance is explicitly incomplete.

### Follow-up items 8 and 9: anonymous browser health

Local validation passed with exit code 0: existing Node 26.13.1, Docker daemon
29.10.0 and cached Playwright 1.66.1 Chromium. The modified existing public test
passed in 21.7 seconds, visiting both desktop and mobile with a fresh browser,
no Authorization headers and private-main access denied. Each viewport returned:
main map 2,943 rows, hero chart 13, departure recommendation 4 and noon route
recommendation 4. All 14 panels rendered, with 13 populated queries per load.
The entire browser test took less than the one-minute query-activity allowance.
Ten hosting guard tests and workflow YAML/shell syntax passed with exit code 0.
Browser screenshots/results were isolated in a transient container; no local
application service was started and no existing measurement PNG was overwritten.

Fresh hosted verification on follow-up commit `abd147c` also passed:

| Check | Result | Evidence |
|---|---|---|
| Anonymous six-hour health workflow | PASS in 59s; desktop/mobile browser test 21.0s; all four critical panels returned the row counts above | [53158075958](https://github.com/gowthamsandaka/shaderoute/actions/runs/53158075958) |
| Monthly keep-alive, with required-panel guards | PASS; successful health recorded at 15:22:32 UTC / 20:52:32 IST | [53158080431](https://github.com/gowthamsandaka/shaderoute/actions/runs/53158080431) |
| Worker and ten hosting regressions | PASS | [53158075882](https://github.com/gowthamsandaka/shaderoute/actions/runs/53158075882) |

The monthly job produced `e2eaa631e48db812eb963e4a639ff2027b26b83d`;
local main fast-forwarded to it before saving these results. Both workflows were
manually dispatched, not observed timed firings. All local application services
were confirmed stopped. The hosted browser query activity also fits within the
one-minute assumption; the five-minute suspension tail remains in every isolated
run's CU budget. These verification runs are extra, not the recurring schedule.

## Original Neon migration acceptance (historical)

Verified 1 January 2027 UTC, using only the personal stack
https://gowthamb1711.grafana.net and its service-account-authenticated HTTP API.
Original datasource/share and stopped-stack readback: 12:57 UTC (18:27 IST).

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
