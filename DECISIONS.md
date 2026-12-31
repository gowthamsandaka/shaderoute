# Decisions and verified constraints

- Project data/code live in `/home/sandakag/projects/shaderoute` in Ubuntu 22.04 WSL, never `/mnt/c`.
- Docker Engine runs inside Ubuntu WSL (Snap Docker Engine 29.10.0, Docker Compose 5.7.2). Docker Desktop is not used. The Linux user belongs to the `docker` group.
- WSL GitHub CLI was installed because `gh` was absent. It is not authenticated. Windows CLI identity is not copied into WSL; user requested `gowthamsandaka`. Authenticate in WSL before creating/pushing a personal repo.
- Grafana Cloud MCP tools were not exposed. The user's existing GCX OAuth context `personal` was verified as `https://gowthamb1711.grafana.net`, edition Cloud Free. The unrelated `prod` context was not used for project resources.
- Personal-stack inventory was read before changes. The ShadeRoute folder (UID `shaderoute`) and three dashboard definitions (`shaderoute-main`, `shaderoute-health`, `shaderoute-public`) were created and read back without changing pre-existing resources. They are not data-verified Cloud dashboards yet.
- The personal stack enables PDC and public-dashboard feature flags and grants dashboard-sharing/resource permissions, but PDC's plugin proxy returned HTTP 403 `plugin proxy route access denied`. This workflow stopped; normal permission correction/reauthentication is required. No alternate client, account, cookies or credential transfer was used to bypass the denial.
- The optional Compose `cloud` profile contains a PDC agent restricted to `postgres:5432`, with credentials supplied only through ignored `.env`. It has not been started. No public share URL was created because the data connection cannot yet be verified. No paid feature was enabled.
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
