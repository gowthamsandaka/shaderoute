# ShadeRoute - How hot is my walk?

Compare real Chennai walking routes and departure hours using estimated shade,
sun minutes and archived/forecast weather. The shortest route is not always the
least sunny. ShadeRoute uses public OpenStreetMap streets/buildings, Meta/WRI
canopy-height COGs, pvlib solar geometry and Open-Meteo weather, with no visitor
location collection, accounts, machine learning or custom Grafana plugins.

**This is a shade and sun-exposure estimate, not street-level temperature,
medical advice, heat-safety advice or a guarantee of a walkable/accessibility-safe route.**

## Delivery status

The local computation and dashboards are separate from Grafana Cloud.
The personal Cloud Free stack is verified as
https://gowthamb1711.grafana.net and has a dedicated **ShadeRoute** folder.
The main, health and fixed public-replay dashboards are connected and verified.
After the user completed normal PDC setup, the existing datasource health returned
**OK: Database Connection OK**. All **1,583 Cloud panel queries** passed, including
all 104 main scenario/trip/hour selections. Saved dashboards match repository JSON.
No paid feature was enabled.
The personal repository is https://github.com/gowthamsandaka/shaderoute.
Linux Git uses the user's already-authenticated GitHub CLI through WSL
interoperability; credentials are not copied into WSL or committed.

Cloud definitions, verified against repository source:

- https://gowthamb1711.grafana.net/d/shaderoute-main
- https://gowthamb1711.grafana.net/d/shaderoute-health
- https://gowthamb1711.grafana.net/d/shaderoute-public

These are authenticated dashboard URLs. The fixed replay is also available without login:

**https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68**

A fresh signed-out Chromium session verified all 14 public panels on desktop and
phone, populated anonymous query responses, maps/charts and the sandboxed
attribution panel. Main and health dashboards remain private. The public link
depends on the laptop's PostGIS/PDC connection staying online.
See [panel-by-panel Cloud acceptance](./docs/CLOUD_VALIDATION.md) for the complete
results, commands, runtime requirements and submission step.

The user-supplied service account token is stored only in ignored `.env` as
`GRAFANA_CLOUD_TOKEN`, with `GRAFANA_CLOUD_URL` restricted to the personal stack.
Publication and validation use that token directly with the personal Grafana HTTP
API. The working user-created datasource is named `shaderoute-postgres`, UID
`fg90un5lo1iiof`; source JSON and local provisioning use the same UID. No duplicate
Cloud datasource was created. Its reader is `shaderoute_reader`, database
`shaderoute`, host `postgres:5432`, SSL disabled inside the encrypted PDC tunnel.
The service account token is not a PDC signing token.

PDC remains the verified active connection. The user subsequently requested
Neon hosting to remove the laptop dependency; that migration is not yet active.
The personal Neon project `shaderoute` and `production` branch exist, and the
`shaderoute` database was created. No paid resource or trial was enabled.

### Laptop-independent Neon hosting: preparation status

The Connect window's normal browser security policy blocked automatic transfer
of its database URL to a local receiver. The receiver was stopped and removed;
no browser policy, authentication or TLS check was bypassed. To continue, save
the owner's connection URL locally in `neon-connection.env` as
`NEON_DATABASE_URL=postgresql://...`, without putting it into chat or Git.
It must target the personal project's `shaderoute` database, not `neondb`.

Prepared components:

- [Transactional migration](./scripts/migrate_neon.py): copies all eight project
  tables from a repeatable-read snapshot, verifies counts and SHA-256 content,
  preserves the pipeline sequence and refuses replay into an existing target.
  It requires encrypted Neon connections and creates separate reader and
  narrowly scoped refresh roles; the owner credential never goes to Grafana or CI.
- [Hourly workflow](./.github/workflows/refresh-neon.yml): requests a run at minute
  17 of each UTC hour, with concurrency control and a 20-minute timeout. It uses
  `NEON_DB_HOST` and `NEON_DB_PASSWORD` GitHub secrets for `shaderoute_refresh`,
  mandatory TLS and the worker's `--refresh-only` mode. It is not enabled on the
  default branch while credentials/migration are pending.
- [Verified model artifact](https://github.com/gowthamsandaka/shaderoute/releases/tag/hosted-model-v1):
  eight public-data/model files, about 13 MB unpacked, with SHA-256 validation.
  The workflow downloads this independently of the laptop. It never rebuilds
  routes or deletes historical route/replay data; missing/mismatched model data
  fails explicitly rather than reinitializing the database.

Preparation passed **26 integration-enabled worker tests**, real isolated
PostGIS migration/content/permission/replay checks, and a refresh using a fresh
download of the public model artifact. This is not a successful Neon migration:
Neon data loading, secret configuration, datasource switching and the test with
the laptop stack stopped still require the saved connection file. The existing
working PDC datasource and local services have been left unchanged.

After privately loading the URL into ignored `.env`, the migration command is:

```bash
docker compose run --rm --no-deps -T \
  --env PYTHONPATH=/app --volume "$PWD:/project" \
  worker python /project/scripts/migrate_neon.py
```

Neon's pricing documentation checked on 1 January 2027 lists permanent Free
hosting, 1 GB/project storage and 100 CU-hours/project; the current local database
is about 46 MB. Free compute automatically suspends after five idle minutes and
cannot be kept always awake. GitHub schedules can be delayed and can be disabled
after prolonged repository inactivity. This can provide laptop-independent
on-demand access within quotas, **not a guaranteed 24/7 SLA or zero cold starts**.
Monitor compute/storage use and refresh failures; no paid upgrade is authorized.

## Run in Ubuntu WSL

Prerequisites: Ubuntu 22.04 WSL, Docker Engine running inside WSL with Compose,
Git and OpenSSL. Do not use Docker Desktop or put the project under `/mnt/c`.

```bash
cd ~/projects/shaderoute
# First setup creates independent random secrets in the ignored .env.
bash scripts/setup.sh
# Subsequent starts:
docker compose up -d
docker compose ps
docker compose logs --tail=80 worker
```

Initial public-data ingestion can take several minutes. Never commit `.env`.
Postgres is bound to loopback; both Grafana instances must use `shaderoute_reader`,
never the database administrator. The worker refreshes at most once per hour;
restarts reuse a sufficiently recent forecast instead of calling the API again.
Services restart unless stopped; WSL and Docker must be running.

Local development/backup dashboards:

- Main: http://localhost:3300/d/shaderoute-main
- Pipeline health: http://localhost:3300/d/shaderoute-health
- Fixed summer replay: http://localhost:3300/d/shaderoute-public

Anonymous access is Viewer-only. Open dashboard URLs directly rather than `/login`.
If Windows localhost forwarding fails, run `hostname -I` in WSL and use that IP
on port 3300. The main dashboard is the local home dashboard.
Port 3000 on Windows was already owned by an unrelated Grafana 13.4.1 instance,
which caused the observed login screen. This project's WSL Grafana is separate;
3300 avoids that collision without changing or stopping the unrelated service.

## Dashboard evidence

![Verified anonymous Grafana Cloud replay](./docs/screenshots/shaderoute-cloud-public-desktop.png)

![Route and departure decision](./docs/screenshots/shaderoute-main-desktop.png)
![Blue shade and orange direct sun, with OSM attribution](./docs/screenshots/shaderoute-main-map.png)
![All 13 departure hours and the sun/extra-walking trade-off](./docs/screenshots/shaderoute-main-chart.png)

[Phone decision view](./docs/screenshots/shaderoute-main-mobile.png) |
[Phone hourly chart](./docs/screenshots/shaderoute-main-mobile-chart.png) |
[Fixed replay](./docs/screenshots/shaderoute-public-desktop.png) |
[Pipeline health](./docs/screenshots/shaderoute-health-desktop.png)

## Walks and model

Edit `config/routes.yaml` to replace public landmark coordinates and labels.
Changing the configuration invalidates the model cache on the next worker start.
Keep the existing `trip_id` values when replacing `name`, `from_label`,
`from_lat`, `from_lon`, `to_label`, `to_lat` and `to_lon`, then run
`docker compose restart worker`. Also update landmark titles in the fixed
public dashboard JSON. Adding/removing trips requires corresponding public
panels; the interactive main dashboard reads trip names from the database.
These verified defaults each have genuinely different shortest/shade variants:

| Trip | Shortest length | Shade length | Extra walking |
|---|---:|---:|---:|
| Panagal Park to Natesan Park | 1,031 m | 1,280 m | 3.1 min |
| Teynampet Metro to Natesan Park | 2,070 m | 2,303 m | 2.9 min |
| Teynampet Metro to Valluvar Kottam | 1,810 m | 2,019 m | 2.6 min |
| Panagal Park to Valluvar Kottam | 2,067 m | 2,114 m | 0.6 min |

The 2 m surface grid combines buildings and canopy using the maximum height.
Routes are sampled every 5 m. Defaults are 4.8 km/h walking speed, 9 m buildings
when tags are absent, 3.2 m per tagged level, a 150 m shadow-ray limit and a
32 C feels-like threshold for heat-associated sun minutes.
Every modeled building's height and method are saved in `/data/modeled_buildings.geojson`.
Weather is sampled at the departure hour, not minute by minute.
Cloud cover is shown, but never silently changes geometric shadows.

The verified hot/mostly-clear replay date is **2026-05-21**. The shade variant has
no greater sun minutes in 11/13 daylight hours for Panagal-to-Natesan and
Teynampet-to-Natesan, and 13/13 for the other two trips. It does not win every
hour; the dashboard must expose that trade-off rather than imply guaranteed benefit.
The early/late "best" hour may be below the model's 3-degree sun threshold.

Examples from the actual May replay:

- Teynampet Metro to Valluvar Kottam at 08:00: shade route **5.81 sun minutes**
  versus shortest **11.44**, for about **2.6 extra walking minutes**.
- Teynampet Metro to Natesan Park: the shade route has **6.68 sun minutes at
  08:00**, versus **11.80 at noon** (5.12 fewer). This is modeled exposure,
  not a claim of measured cooling or safety.
- Panagal Park to Natesan Park at 16:00: the shade route is slightly worse
  (**3.92 versus 3.86 sun minutes**) despite its higher shade fraction,
  because the walk is longer.

## Secure Cloud connection

```mermaid
flowchart LR
  OSM[Public OSM streets and buildings] --> Worker[Python worker in WSL]
  CHM[Public Meta/WRI canopy COGs] --> Worker
  Weather[Open-Meteo forecast and archive] --> Worker
  Worker --> DB[PostGIS in WSL]
  DB --> Local[Local Grafana OSS]
  Cloud[Personal Grafana Cloud Free] -->|encrypted query tunnel| PDC[Connected PDC agent in WSL]
  PDC -->|only postgres:5432, read-only role| DB
  Viewer[Public viewer] --> Public[Verified variable-free externally shared replay]
  Public --> Cloud
```

1. Use only the personal stack and normal account permissions. The earlier
   PDC setup blocker was resolved by the user; do not extract browser credentials.
2. In https://gowthamb1711.grafana.net/connections/private-data-source-connections,
   reuse the user's connected PDC network and its stack-scoped signing token.
   Confirm the free plan remains selected; do not accept a paid upgrade.
3. Save `GCLOUD_PDC_SIGNING_TOKEN`, `GCLOUD_HOSTED_GRAFANA_ID=1443997` and
   `GCLOUD_PDC_CLUSTER=prod-ap-south-1` only in `.env`. Add `COMPOSE_PROFILES=cloud`.
   The token must have `pdc-signing:write`. Do not paste it into chat.
4. Run `docker compose up -d`. The included PDC service restricts destinations
   to `postgres:5432` and uses environment variables, not token-bearing CLI arguments.
   Alternatively use the Docker setup names `PDC_TOKEN`, `PDC_CLUSTER` and
   `PDC_HOSTED_GRAFANA_ID` in ignored `.env`, then start only the agent with
   `docker compose --profile cloud up -d pdc-agent`. These map to the image's
   `GCLOUD_*` variables; the older environment names remain compatible.
   Do not start it until all setup values for the selected network are present.
5. Reuse the PostgreSQL datasource named `shaderoute-postgres`, stable UID
   `fg90un5lo1iiof`, hostname `postgres:5432`, database `shaderoute`,
   user `shaderoute_reader` and its secret from `.env`. Select the authorized PDC network.
   Verify datasource health and a real `SELECT count(*) FROM routes` query.
6. With `GRAFANA_CLOUD_URL` and `GRAFANA_CLOUD_TOKEN` in ignored `.env`,
   run `bash scripts/publish_cloud.sh personal`
   to deploy the JSON from `grafana/dashboards/` to the Cloud ShadeRoute folder.
   Never make Cloud-only edits or overwrite anything outside that folder.
7. Share only the variable-free replay dashboard using **Anyone with the link**.
   Do not choose paid external email sharing. Verify every public panel without login.

The laptop must remain awake with WSL, Docker, PostGIS and PDC online for Cloud
queries. PDC is a query tunnel, not a database copy or always-on hosting service.
If a write times out, read the resource back; never blindly replay the write.

## Validation

```bash
docker compose run --rm --no-deps -T worker python -m pytest -q tests
docker compose run --rm --no-deps -T -e SHADEROUTE_INTEGRATION=1 worker python -m pytest -q tests
python3 scripts/validate_dashboards.py
python3 scripts/validate_dashboards.py --grafana-url http://localhost:3300 --cloud
docker compose run --rm --no-deps -T worker python -m shaderoute.cli --replay-only --export-shadows
```

The current verified worker suite has **22 passing tests** with integration
enabled. Dashboard SQL validation covered **104 variable combinations, 1,583
SQL queries and 53 local Grafana query results**; the same **1,583 panel queries
also passed through the Cloud API**. Five real Chromium browser tests
cover the three local dashboards, denied anonymous creation and signed-out Cloud
replay on desktop/phone. They scroll
lazy panels, inspect query errors and render the route map; the selected replay
recommendation must appear within 10 seconds.
Cached replay also completed on an **internal Docker network without Internet
egress**, retaining 104 replay summaries and exporting all three shadow images.

The integration suite checks actual PostGIS reader restrictions, API-outage
retention/failure logging and cached replay recomputation. Replay needs the local
database and cached raster, but no weather API or source-data download.
Intentional validation failures appear in pipeline history with explicit test job names.
GitHub Actions runs worker unit tests; the three ingested-database integration
cases are intentionally skipped there and exercised by the full local command above.
The published-source CI run passed **19 tests with those 3 intentional skips**.
A fresh GitHub clone booted with independent generated secrets, empty volumes
and separate ports/network, then produced **8 routes and 208 summaries**.
The same 22 worker tests, 4 browser tests and full dashboard validator all passed.
Only the isolated acceptance containers/volumes/network were removed afterwards;
the main stack remains running. This verifies local clean-room restoration,
independently of the subsequently verified Cloud connection and public share.

Browser validation is under `tests/browser`:

```bash
cd tests/browser
npm ci
npm run build
npx playwright install --with-deps chromium
npm test
# Include signed-out Cloud desktop/phone acceptance:
GRAFANA_PUBLIC_URL=https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68 npm test
```

If host browser libraries are unavailable, use the matching official Playwright
Docker image on the Compose network rather than altering the project model:
`bash scripts/test_browser.sh`. This avoids privileged host-library installation.
Screenshots and 08:00/12:00/16:00 shadow PNGs are saved under `docs/screenshots/`.

## Backup public hosting

This alternative exposes **only local Grafana**, never Postgres. It requires
an awake laptop and Internet access; temporary URLs are not stable hosting.
Do not use it to bypass a Cloud permission denial.

The optional Compose `public` profile provides an independent local fallback.
It is not needed for the verified Cloud public link above:

```bash
docker compose up -d cloudflared
docker compose logs --no-color cloudflared \
  | grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' | tail -1
```

Append `/d/shaderoute-public` to the generated URL. No account, domain, token
or paid plan is created. The hostname can change whenever the tunnel restarts.
Keep Windows awake, Ubuntu WSL, Docker, PostGIS, Grafana, the worker and
cloudflared running. After a laptop restart, start these services again.

On 1 January 2027, a first anonymous public Chromium run passed the replay,
health and write-denial journeys, but exceeded the main decision timing limit.
Subsequent generated hostnames failed normal certificate validation and DNS
resolution. No TLS validation was disabled. Therefore **no current public URL
for this fallback is certified working**. Use the verified Grafana Cloud public
link instead; normal network/DNS/CA trust remediation is required before relying
on a quick tunnel.

```bash
# Run inside WSL; download the official Linux binary only if not installed.
mkdir -p ~/.local/bin
curl -fL https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 \
  -o ~/.local/bin/cloudflared
chmod 755 ~/.local/bin/cloudflared
~/.local/bin/cloudflared --version
~/.local/bin/cloudflared tunnel --url http://localhost:3300
```

For a stable named tunnel, use your own existing Cloudflare account/domain and
normal login; none has been registered on your behalf.

## Golden Grot entry

Target: **2027 Personal category**, not the closed 2026 award.
Official requirements: created with Grafana, live/currently maintained and
publicly shareable by link **or screenshot**. Cloud hosting is our project
requirement, not an exclusive contest requirement.

Submit through https://pretalx.com/grafanacon-2027/cfp by **January 11, 2027,
11:59 p.m. EST (January 12, 10:29 a.m. IST)**. Hosting a dashboard or repository
does not submit an entry. Nothing has been submitted automatically.

Suggested story: "How hot is my walk? ShadeRoute makes a daily Chennai walking
decision visible: whether a shadier detour saves enough sun exposure to justify
the extra minutes, and how that changes through the day. It combines openly
licensed streets, canopy heights and weather with a transparent geometric model."
Include the decision dashboard, replay and source/uncertainty screenshots;
provide real numerical examples, not unverified cooling or safety claims.

Before submitting, walk the routes to check (1) pedestrian access and crossings,
(2) modeled shade at 08:00/noon/16:00 and missing/changed canopy or buildings,
and (3) whether the extra walking-time trade-off is useful in practice.

## Limitations and attribution

The CHM imagery is from **2020-02-14 to 2020-04-18**, not live tree cover.
98.8% of buildings used the default height; ground elevation, tree transparency,
weather changes during a walk and shadows beyond 150 m are not modeled.
Grid cells underneath buildings/canopy are treated as shaded.
OSM access, construction, sidewalks and accessibility require on-foot checking.
Weather describes an area, not measured street conditions.

- Copyright OpenStreetMap contributors, ODbL 1.0.
- Meta and World Resources Institute (WRI), High Resolution Canopy Height Maps, CC BY 4.0.
- Weather data by Open-Meteo.com, CC BY 4.0.

See [ATTRIBUTION.md](./ATTRIBUTION.md), [DECISIONS.md](./DECISIONS.md) and
[PROGRESS.md](./PROGRESS.md). Use only the personal GitHub account `gowthamsandaka`.

## Personal GitHub publication

The repository was created with the existing GitHub CLI account
`gowthamsandaka`. Commands run from WSL; Git itself is Linux Git. The standard
GitHub CLI credential helper supplies credentials only for the Git transaction,
without copying authentication files into WSL:

```bash
cd ~/projects/shaderoute
gh.exe api user --jq .login
# Proceed only if the login above is exactly gowthamsandaka.
git -c credential.helper='!gh.exe auth git-credential' push -u origin main
```

On Linux without WSL interoperability, authenticate native `gh` normally and
use `gh auth setup-git` before pushing. Never use another GitHub account.
Publication is not the award submission.
