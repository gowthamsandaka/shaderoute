# Build progress

## Latest public acceptance

- [x] Corrected shade-cluster and Plant Here distance calculations to measure
  only endpoints in the matching shaded/unshaded run; sample indexes display
  as integers and route lengths to one decimal.
- [x] Fixed the shade-evidence ring to show separate Shade and Direct sun
  values. Personal Grafana read-back matches the repository; the anonymous
  share still works, with zero panel overlaps.
- [x] Fresh anonymous acceptance passed all 29 panels on desktop and
  390×844 phone emulation; all 23 query responses per view returned data,
  both maps returned 2,943 samples, and segment distances passed sample-span
  bounds. The ring displays both exposure fields.
- [x] Captured each public panel individually on desktop and phone. Entry
  screenshots are viewport-only so virtualized off-screen panels are not
  mistaken for blank content.
- [x] Latest measured response: 635,184 decoded query bytes per viewport;
  104,163 desktop / 104,016 phone compressed query-body bytes. This is not a
  direct Neon egress measurement.
- [x] CI-equivalent worker suite: 23 passed, 3 intentional skips; all 12
  hosting-guard regressions passed.
- [x] GitHub worker CI 53264013846 and anonymous public health 53264219579
  passed on the pushed branch.
- [ ] Owner actions: add personal story text and photos, record the demo,
  optionally test a physical phone, and submit the award form.

## Expanded Golden Grot presentation

- [x] Step 1 redesign complete: dynamic header, big verdict, 41.4% noon headline,
  practical departure/noon advice and real lengths.
- [x] Native award visuals complete: verdict/tiles/evidence ring, 13-frame replay
  strip, shade-cluster and Plant Here tables, 13-hour Shadow Clock, shadow
  frames, sun science card, Esri satellite map and photo placeholder.
- [x] Apache ECharts/Business Charts and Grafana Pages are unavailable or
  unconfirmed in the personal stack; native panels are used and Pages status is
  documented honestly. No broken plugin or hidden Page link is claimed.
- [x] NASA GIBS MODIS 8-day LST was verified and licensed as 1 km imagery, but
  not integrated as street heat. Esri World Imagery loads on public desktop/phone.
- [x] Submission pack created: 100-word summary, 300-word description, links,
  2–3 minute demo script and docs/photos naming guide.
- [x] 29 public panels and 23 anonymous datasource query responses per viewport
  validated against the fixed replay; historical expanded-presentation checks
  also covered 1,596 Cloud panel queries and 104 main selections.

## Current public story request

- [x] Data-backed Chennai/date/noon feels-like header, full question, full-width
  map, clean no-label CARTO basemap and distinct four-walk symbols.
- [x] Computed noon headline: 41.4%, Panagal Park to Valluvar Kottam; sub-minute
  savings correctly say "No detour needed".
- [x] Practical best/worst departures use only 08:00-17:00; charts retain all
  06:00-18:00 hours and two nonredundant sun-minute series.
- [x] Stored UV is absent, so its empty column is removed. Real lengths use one
  decimal; table widths and heights improved.
- [x] Google 2.5D and GHSL licenses/geographic scope/resolution assessed; no
  validated individual Chennai height replacement accepted. Defaults remain
  98.81%, with explicit model and 1 m canopy limitations.
- [x] Personal Cloud publication read back; 1,585 queries, 104 main selections,
  three actual-SQL edge fixtures and 12 hosting guard tests passed.
- [x] Latest version-14 desktop/phone screenshots and visible-table captures
  passed; latest anonymous browser acceptance took about 1 minute and all
  Cloud queries returned data.
- [x] Story/screenshots commit b64c597 published. Hosted public health
  53167696826 passed in 28.0s (56s job), CI 53167697166 passed 23 worker tests
  with three intentional integration skips and 12 hosting guards, and monthly
  53167701067 passed all 12 public query panels. Its bot commit 79f1626 was
  safely fast-forwarded before recording this evidence.

See [current presentation report](./docs/PUBLIC_STORY.md). Earlier sections below
preserve their original historical counts and hosting milestones.

## Current free-tier hardening request

- [x] Follow-up items 8/9: explicit health/keep-alive CU wake breakdown and revised
  egress for two anonymous browser loads per six-hour run. Fresh local desktop/
  mobile acceptance passed: map 2,943 rows, hero 13, both recommendations 4 each.
  Ten hosting regressions and workflow syntax passed; no login/service token.
- [x] Follow-up hosted health 53158075958 passed the same anonymous desktop/mobile
  critical-panel checks in 21.0s. Keep-alive 53158080431 and CI 53158075882 passed;
  monthly bot commit e2eaa63 was fast-forwarded before recording evidence.

- [x] Personal Neon production compute changed from 0.25-2 CU to fixed 0.25 CU;
  five-minute Free suspension preserved; setting read back.
- [x] Actual console usage and SQL database size measured; 31-day normal/voting
  compute/egress and storage-growth assumptions documented, including free-limit
  failures under heavy voting traffic.
- [x] Only ShadeRoute public share inventoried; auto-refresh OFF. All map samples
  and tooltip fields retained, under-8-mm coordinate displacement, 9.93% smaller
  JSON and about 33% smaller compressed query transfer.
- [x] Three-hour refresh, six-hour data health and monthly activity workflows
  implemented; manual dispatch retained. YAML/shell syntax passed.
- [x] Eight mocked hosting guard regressions, actual primary preflight, all 1,583
  Cloud queries/104 selections and signed-out desktop/mobile public test passed.
- [ ] Standby needs owner-created personal Free project/private connection file.
  Full-copy mode, gated dual refresh and failover runbook prepared; no drill claimed.
- [x] Hardening commit eba4884 published. Fresh hosted refresh/public proof
  53155167512, health 53155170935, monthly activity 53155174260 and worker/hosting
  CI 53155036250 all passed. All three operational workflows read back active.
- [x] Monthly bot commit ea24e37 records successful health at 14:57:51 UTC;
  local main fast-forwarded before recording evidence. These are manual-run
  proofs, not claims of observed scheduled executions or guaranteed email.

The sections below preserve earlier implementation/migration evidence; their
hourly refresh and running-container references describe earlier stages.

## Phase 0 — Environment and access
- [x] Ubuntu 22.04 WSL, Docker Engine 29.10.0, Compose 5.7.2.
- [x] Docker runs in WSL; current Linux user is in the `docker` group. Docker Desktop distribution was not used.
- [x] Project path: `/home/sandakag/projects/shaderoute`.
- [x] Personal Grafana Cloud Free target, inventory and ShadeRoute folder verified through the user's GCX OAuth context.
- [x] Main, health and fixed public-replay dashboard definitions deployed to the personal ShadeRoute folder and read back.
- [x] Final Cloud updates verified with canonical source parity: 16 main, 11 health and 14 fixed replay panels; all 1,583 Cloud panel queries populated across 104 main selections.
- [x] After user-completed PDC setup, datasource health returned OK / Database Connection OK. Working UID `fg90un5lo1iiof` preserved without a duplicate Cloud datasource.
- [x] Fixed replay public share enabled and read back; fresh signed-out Chromium verified all 14 panels, desktop/phone maps and charts, populated public queries and private-main access denial.
- [x] Existing GitHub CLI account `gowthamsandaka` verified through WSL interoperability; personal public repository published with Linux Git and exact remote commit readback.

## Implementation
- [x] Initial repository, Compose services, PostGIS schema, Grafana provisioning, and data/config contracts.
- [x] OSM walking/building, Meta/WRI canopy COG, and Open-Meteo forecast/archive ingestion modules.
- [x] 2 m height grid, local pvlib solar positions, ray-marched shade, and fastest/shade-aware routes.
- [x] Initial worker orchestration, focused tests, and two provisioned dashboard definitions.
- [x] Worker container build and 22 tests with actual-PostGIS integration enabled.
- [x] Live and replay ingestion completed: 8 routes and 104 hourly summaries per scenario; selected replay date is 2026-05-21.
- [x] Main interactive decision, pipeline-health and fixed replay dashboards provisioned. Validation passed 104 combinations, 1,583 SQL queries and 53 Grafana results; source-identical local readback verified.
- [x] Weather outage retention/logging, read-only role restrictions and cached offline replay recomputation tested.
- [x] Real replay shadow images at 08:00, noon and 16:00 exported and visually checked.
- [x] First-run secret generation, optional restricted PDC service, native Git initialization, architecture/hosting/submission documentation and CI worker tests.
- [x] Four Chromium browser tests passed, including all lazy dashboard panels, rendered route map and anonymous write denial; desktop/mobile/map screenshots saved.
- [x] Final mobile heroes have readable spaced/rotated hour labels, and maps display OSM credit. Cached replay completed on an internal no-egress Docker network with 104 retained summaries.
- [x] Final fresh GitHub clone with independent secrets and empty isolated volumes produced 8 routes and 208 summaries. Full dashboard validation, 4 desktop/phone browser tests and 22 integration-enabled worker tests passed.
- [x] GitHub source publication using Linux Git and the verified gowthamsandaka CLI credential helper; Actions passed 19 unit tests with 3 intentional integration skips.
- [x] Only isolated clean-room containers/volumes/network were removed. Main Grafana, PostGIS and worker remain running.
- [x] Full Cloud/public-link acceptance passed. Five browser tests and 22 integration-enabled worker tests passed with exit code 0.
- [ ] Award submission remains a separate user action through the official 2027 Personal entry portal.
- [x] Added and started the requested optional local-only Cloudflare Tunnel Compose service.
- [ ] Current fallback link validation: blocked by normal certificate-trust/DNS failures on regenerated quick-tunnel hostnames. Earlier replay/health/write-denial passes are not treated as final acceptance.
- [x] User-supplied service account token transferred directly into ignored WSL `.env`; personal HTTPS API successfully read the ShadeRoute folder and existing datasource. No token displayed, `.env` untracked with permissions 600.
- [x] User resolved the initial PDC connection; the agent ran on the Postgres Compose network and queries were healthy. That agent is now stopped after the verified Neon migration. Earlier network-unreachable diagnostics are historical, not current.
- [x] Hosted Option B was unnecessary for the PDC acceptance run. The user later created a personal Neon project and requested a laptop-independent migration; see current hosting status below.
- [x] Existing agent service renamed `pdc-agent`, with Docker-page `PDC_*` variable mapping and backwards-compatible `GCLOUD_*` values; same Postgres network and restricted SSH destination retained.
- [x] The failed browser-token transfer was not bypassed. User supplied normal PDC setup; existing values were preserved and end-to-end Cloud/public query results verified.
- [x] Public URL: https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68. Originally PDC-backed; now Neon-backed with no laptop runtime dependency.

## Current Neon migration request

- [x] User-created personal project `shaderoute`, production branch confirmed; database `shaderoute` created and selected without a paid upgrade.
- [x] After browser CSP blocked loopback transfer, user saved the URL locally. Privately loaded into ignored `.env`, permissions 600; receiver removed, no policy bypass or printed credential.
- [x] Prepared migration with eight-table snapshot/count/content-hash verification, preserved sequence, mandatory hosted TLS, restricted reader/refresh roles and no blind replay into a populated target.
- [x] Migration tested on isolated real PostGIS; data/permissions/no-replay checks passed and isolated resources removed.
- [x] Published credential-free immutable model release; fresh download/checksum and real local refresh succeeded without using the laptop's model volume.
- [x] Worker TLS and refresh-only changes built and tested: 26 tests passed with real PostGIS integration.
- [x] All eight tables loaded into Neon in one transaction with identical counts/content hashes and preserved sequence. Actual Neon TLS and restricted reader/refresh role checks passed; PostgreSQL 18, PostGIS 3.6.4, about 41 MB storage.
- [x] Hourly workflow active on main at minute 17 UTC, using only limited refresh credentials in personal repository secrets. First hosted run 53140121713 passed in 2m50s.
- [x] Existing Cloud datasource UID preserved; Neon host, SSL require and PDC disabled read back, health OK / Database Connection OK.
- [x] All five laptop services stopped without deleting volumes. All 1,583 Cloud panel queries across 104 main selections and canonical parity passed while they remained stopped.
- [x] GitHub-hosted full refresh/public proof 53141020450 passed in 3m57s; signed-out desktop/phone public test passed for all 14 panels, with screenshot artifacts saved for 14 days.
- [x] Current cloud-only validator works without local applications. Free-tier sleeping/quotas, scheduling delays and future storage growth documented; no guaranteed uptime SLA or paid upgrade claimed.
