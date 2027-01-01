# Build progress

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
- [x] User resolved the PDC connection; agent is running on the Postgres Compose network and the real datasource query path is healthy. Earlier network-unreachable diagnostics are historical, not current.
- [x] Hosted Option B was unnecessary for the PDC acceptance run. The user later created a personal Neon project and requested a laptop-independent migration; see current hosting status below.
- [x] Existing agent service renamed `pdc-agent`, with Docker-page `PDC_*` variable mapping and backwards-compatible `GCLOUD_*` values; same Postgres network and restricted SSH destination retained.
- [x] The failed browser-token transfer was not bypassed. User supplied normal PDC setup; existing values were preserved and end-to-end Cloud/public query results verified.
- [x] Public URL: https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68. WSL, Docker, PostGIS, worker and PDC must remain online.

## Current Neon migration request

- [x] User-created personal project `shaderoute`, production branch confirmed; database `shaderoute` created and selected without a paid upgrade.
- [ ] Owner connection transfer: browser CSP blocks loopback requests. Receiver removed; user must save the connection URL in a local file. No credentials transferred, no policy bypass.
- [x] Prepared migration with eight-table snapshot/count/content-hash verification, preserved sequence, mandatory hosted TLS, restricted reader/refresh roles and no blind replay into a populated target.
- [x] Migration tested on isolated real PostGIS; data/permissions/no-replay checks passed and isolated resources removed.
- [x] Published credential-free immutable model release; fresh download/checksum and real local refresh succeeded without using the laptop's model volume.
- [x] Worker TLS and refresh-only changes built and tested: 26 tests passed with real PostGIS integration.
- [ ] Hourly workflow prepared, not active on default branch; requires migrated Neon data and personal GitHub secrets.
- [ ] Existing Cloud datasource switch and public-link validation with laptop stack stopped: pending connection file, preserving the working PDC setup in the meantime.
