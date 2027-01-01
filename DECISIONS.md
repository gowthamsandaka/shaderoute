# Decisions and verified constraints

## Walk-now verdict thresholds

- **Take the shade route**: replay noon feels-like temperature is at least
  40 °C and the shade route saves at least 2 modeled direct-sun minutes.
- **Walk now**: the shade saving is below 1 modeled minute, or replay noon
  feels-like temperature is below 40 °C.
- **Wait until 17:00**: neither of the two thresholds above applies.

These thresholds are presentation rules, not medical or heat-safety advice.
The 2026-05-21 replay returns **Take the shade route** at noon.

## Current free-tier hardening

- Fixed production compute at 0.25 CU, preserving mandatory Free scale-to-zero.
  This caps size, not monthly awake-time consumption or free egress.
- Preserve every five-metre route sample and tooltip. Seven-decimal coordinates
  change location by less than 8 mm; no lossy coarse shade aggregation is used.
- Change hosted refresh to three-hourly and add six-hour actual public-data checks.
  A monthly health-outcome commit mitigates inactivity disabling even during an
  outage; failed health still fails visibly. No absolute scheduler guarantee.
- The owner reserves creation of the separate personal Free standby project.
  Prepare consistent full-copy and explicit failover, never pretend a gated
  refresh step is a provisioned standby. No automatic failover or destructive sync.
- Standby reader credentials stay in ignored `.env`; only its restricted refresh
  host/password may enter GitHub secrets after validation. Never use owner
  credentials as a failover fallback; preserve the existing datasource UID/share.
- Plan traffic against 5 GB/project egress as well as 100 CU-hours/project.
  At 1,000 visits/day during seven voting days, estimated monthly egress exceeds
  Free. No paid upgrade, quota bypass or unlimited-free-traffic claim is authorized.

## Earlier build and migration evidence

- Project data/code live in `/home/sandakag/projects/shaderoute` in Ubuntu 22.04 WSL, never `/mnt/c`.
- Docker Engine runs inside Ubuntu WSL (Snap Docker Engine 29.10.0, Docker Compose 5.7.2). Docker Desktop is not used. The Linux user belongs to the `docker` group.
- Native WSL `gh` is unauthenticated. The existing `gh.exe` account was verified as `gowthamsandaka` through WSL interoperability. Linux Git used its standard credential helper to publish the personal repository; no authentication files/tokens were copied into WSL.
- Grafana Cloud MCP tools were not exposed. The user's existing GCX OAuth context `personal` was verified as `https://gowthamb1711.grafana.net`, edition Cloud Free. The unrelated `prod` context was not used for project resources.
- Personal-stack inventory was read before changes. Only the ShadeRoute folder (UID `shaderoute`) and three dashboards (`shaderoute-main`, `shaderoute-health`, `shaderoute-public`) were published and read back. All 1,583 Cloud panel queries passed, including all 104 main selections.
- The earlier PDC proxy HTTP 403 stopped that setup workflow. The user subsequently completed normal setup; no alternate account, cookies or credential extraction bypassed the denial. The service-token datasource health is now OK / Database Connection OK.
- The running Compose `pdc-agent` is restricted to `postgres:5432`, with credentials only in ignored `.env`. The fixed replay public share is verified without login on desktop/phone. No paid feature was enabled; main/health remain private and Postgres is not publicly exposed.
- Preserve the working user-created Cloud datasource UID `fg90un5lo1iiof`, named `shaderoute-postgres`, rather than creating a duplicate. All source JSON and local provisioning use this UID. Local provisioning uses the matching name to avoid trying to replace the UID of its previous differently named provisioned datasource; existing local data was preserved.
- Final publication/Cloud validation use the user-supplied service token through the exact personal-stack HTTP API, not the employer GCX context. Hosted Option B is unnecessary now that PDC works; no provider account was created.
- Default area is T. Nagar / Teynampet, Chennai, India; editable landmarks are in `config/routes.yaml`.
- Canopy uses Source Cooperative Meta/WRI CHM v2 public COGs and spatial tile index; attribution is in `ATTRIBUTION.md`.
- Shadow output is an estimate based on rasterized surface heights, not observed street temperature or medical/heat-safety advice.
- PostGIS is published only on loopback. Grafana uses a separate read-only Postgres role. No database port is exposed publicly.
- The verified summer replay date is 2026-05-21, selected from the latest available May archive for Chennai. The run loaded 24 hourly weather rows and produced 104 route-hour summaries per scenario.
- The selected CHM v2 tile (`1233122120.tif`) has an acquisition range of 2020-02-14 to 2020-04-18. OSM building height/level tags were unavailable for most footprints, so the documented default was used for 98.8% of 4,445 buildings.
- Replay validation found no greater sun minutes on the shade variant in 11/13 hours for Panagal-to-Natesan and Teynampet-to-Natesan, and 13/13 for the other trips. The longer shade route is not always better; comparisons must include extra walking time.
- API outage validation retained the exact weather rows and recorded an explicit failed pipeline run. Cached replay recomputation returned the same 104 summaries without weather API access. Reader-role writes were rejected.
- Compose uses project-scoped networks, so a separate clean-room project cannot collide with the main stack's DNS names.
- Windows localhost:3000 reached an unrelated Grafana 13.4.1 listener (PID 2012), while the WSL project served Grafana 13.0.2. The observed login page was not the project server. Local development now uses port 3300; no unrelated process was stopped or changed.
- Local PostgreSQL provisioning sets `jsonData.database` as well as the legacy database property. Frontend Grafana queries need this; backend queries with a manually injected database were not sufficient UI validation.
- The three final Cloud definitions have canonical repository parity. Only server-managed identity/version and equivalent omitted defaults are normalized; SQL, colors, renderer selections, legends and layout must match.
- Final local validation passed 22 worker tests, 4 Chromium desktop/phone tests, 104 variable combinations, 1,583 SQL queries and 53 frontend query results. Cached replay was also tested on an internal Docker network without Internet egress.
- A fresh public GitHub clone with empty isolated volumes produced 8 routes and 208 summaries and passed the same validation. Only its isolated Docker resources were removed; the main stack was preserved.
- GitHub Actions passed 19 worker unit tests; its 3 database integration skips are intentional and covered by the 22-test local/clean-room runs.
- Following the second instruction file, an optional `cloudflared` Compose service exposes only the independently owned anonymous local Grafana. It creates no Cloud connection and does not bypass PDC authorization. No token/account/domain/paid feature is used.
- Public fallback verification on 1 January 2027 initially passed replay, health and anonymous write denial, but subsequent quick-tunnel hostnames failed certificate trust and DNS resolution. TLS verification was not bypassed; no reliable quick-tunnel link is claimed. The Grafana Cloud public share is the verified delivery link.
- Latest acceptance: 22 integration-enabled worker tests and 5 real Chromium tests passed (exit code 0). Public browser tests inspect all 14 panels and populated query responses on desktop/phone, including Cloud's sandboxed HTML attribution iframe. Grid-item traversal triggers each lazy panel without weakening the main recommendation's 10-second threshold.
- On 1 January 2027 the user requested Neon hosting for laptop independence after PDC acceptance. The personal Neon `shaderoute` database was created on production. Browser CSP prevented direct connection-string transfer to localhost; that transport stopped without bypassing the policy, and the receiver was removed. The user then saved the connection file, which was privately loaded into ignored `.env`.
- Hosted preparation copies all eight project tables transactionally, compares counts and SHA-256 COPY output, preserves the pipeline sequence, and rejects a populated target rather than replaying. Separate `shaderoute_reader` and `shaderoute_refresh` credentials are generated only in ignored `.env`; owner credentials must never enter Grafana or GitHub Actions.
- The refresh role has SELECT on project tables and INSERT/UPDATE only on weather, summaries, point shade, sources and pipeline history. It has no route-write, delete, schema-owner or administrator permission.
- The hourly worker uses an immutable eight-file, credential-free public model artifact, downloaded and SHA-256-verified from the personal repository. `--refresh-only` refuses missing/mismatched models and does not initialize/rebuild routes, preventing accidental loss of migrated history.
- Hosted preparation passed 26 real-PostGIS worker tests and isolated migration/permission/content/no-replay checks. Actual Neon migration then copied all eight tables with identical counts/SHA-256 content and preserved the pipeline sequence. Client-side libpq TLS was verified; Neon terminates TLS at its proxy, so backend pg_stat_ssl is not the correct client-encryption test.
- Permanent Free Neon hosting automatically scales to zero; storage/compute quotas and GitHub scheduler delays/inactivity apply. No guaranteed 24/7 SLA, always-warm compute or paid upgrade is claimed or authorized.
- Current Cloud datasource UID `fg90un5lo1iiof` is Neon-backed with SSL require and PDC disabled. Local provisioning remains an independent PostGIS backup; all five laptop application services were stopped and their data volumes preserved.
- All 1,583 Cloud queries and canonical dashboard parity passed across 104 main selections with the laptop stack stopped. GitHub-hosted refresh 53140121713 passed in 2m50s; refresh plus signed-out desktop/mobile public proof 53141020450 passed in 3m57s. The active hourly workflow also monitors the public replay and retains screenshots for 14 days.
- Neon currently runs PostgreSQL 18/PostGIS 3.6.4 and uses about 41 MB. Daily historical data grows over time; no unapproved history deletion or paid upgrade was performed.
