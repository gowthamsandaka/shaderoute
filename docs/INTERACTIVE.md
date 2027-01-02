# ShadeRoute: choose your walk

[Open the interactive dashboard](https://gowthamb1711.grafana.net/d/shaderoute-interactive).
Sign in to the personal Grafana stack. This upgrade uses **one dashboard UID**;
subsequent visual fixes update it rather than creating more dashboards.

[The existing public story remains the backup](https://gowthamb1711.grafana.net/public-dashboards/b4bd3b0a4ff841cea7dc2ce2a9e0bf8a).
Its definition, public share and historical replay were not replaced.

## Using it

1. Choose **Start place** and **End place**. There are 47 real named OSM
   landmarks in the model area; end choices exclude your start.
2. Leave the time picker's **To** at **Now**, and select last 2 hours, 24 hours
   or 2 days. The range changes the weather chart; **its end date/hour chooses
   the routes and shade**. Reload manually to fetch newer stored data.
3. Read the full-width verdict, then the route map and walking/sun totals.
   Cyan means geometric shade; amber means potential direct sun.
4. Press the replay's triangle button to play/pause, or scrub its timeline.
   The animation compresses the walk into about 20 seconds; it is not GPS tracking.
5. Compare the same street's 08:00 / 12:00 / 16:00 masks, then orbit the 3D model.

At night, both routes can coincide and sun counters can remain zero. This is
the model's result, not missing data. To inspect daylight, open the time picker,
set an absolute range with **To = today at 12:00 IST**, and apply it.

Default: **Panagal Park to Natesan Park**. The landmark menu is restricted to
the actual roughly 1.88 by 2.34 km raster coverage, not all Chennai. The dashed
coverage inset is drawn from that raster boundary.

## What is calculated

Neon supports **pgRouting 3.8.0**, installed and exercised on the personal
database. The additive model has 836 nodes, 2,280 directed edges, 47 connected
landmarks and 4,445 building footprints. Original route/replay tables remain intact.

- Fastest: shortest walking-network distance.
- More shade / “coolest”: least exposed distance, with a length tie-break
  of one millionth of the edge length. This does **not** predict street temperature.
- Each edge is sampled every 5 m. The last partial interval is weighted by
  its actual length; exposure is not an unweighted sample percentage.
- Building and canopy heights feed the existing 2 m ray-marched shadow model,
  using each date/hour's pvlib solar position.
- Network walking time = distance / 80 m per minute (4.8 km/h).
- Sun minutes = exposed interval distance / 80. Shade percentage uses
  distance weighting.
- Shade/weather are held at the departure hour for the entire network walk.
  Cloud cover is shown, not used to erase geometric exposure.
- Landmarks are snapped to connected nodes within 150 m. **Access between the
  landmark and the network is not modelled or included in the totals.**
- Below 3 degrees solar elevation: no modelled direct sun, **not** safe conditions.

Hourly GitHub Actions refresh Open-Meteo weather, including two days of provider
past-hour data, and preserve the original live-route refresh. Date-specific graph
shade is generated once per missing hour. New graph-hour and shadow-tile history
retains two previous dates, today and one prepared day ahead; older rows in
**these new tables only** are removed. Preparing tomorrow avoids a missing-model
gap when midnight arrives before the next hourly job. This supports 48-hour views
without unlimited growth. Scheduler delays,
API outages and free compute suspension can delay updates.

Verdict rules preserve the project's presentation thresholds:

- Feels-like >=40 C and >=2 min less sun: “Take the coolest route”.
- Sun saving <1 min or feels-like <40 C: “Fastest route is fine”.
- Otherwise: lowest-sun remaining whole-hour departure through 17:00.
- Missing or >2-hour-old weather gets an explicit unavailable/delayed verdict.

These are presentation rules, not medical advice. Least sun can involve a long
detour: compare **both walking times**, not just shade percentage.

## Visual match and honest differences

| Concept | Implemented | Difference |
| --- | --- | --- |
| Choice | Canvas verdict, navy/cyan/amber palette, full-width map, white route outlines, endpoint labels, dashed coverage inset | Built-in Grafana chrome remains. Clean OSM/model context, not satellite or invented thermal imagery. |
| Walk replay | Two animated walkers, play/pause/scrub, weighted sun counters, shade ribbons | Compressed model replay, not a live person's location. |
| Shadow clock | One real route edge, same-scale 2 m grids at 08/12/16, solar-elevation arc, two departure series and noon marker | Grid/model views rather than photorealistic concept art. |
| Street | Data-derived exposed-stretch pin, whole-walk ribbon and marker, genuine OSM building extrusions, photo placeholder | 3D ground preview samples the real mask every 8 m; clock views retain every 2 m cell. Canopy contributes to shadows, not individual reconstructed 3D trees. Graphics lighting is illustrative. |
| Method | Supplied labelled illustration, three licensed source cards, real default-height percentage, plain-English limitations | The supplied image remains an illustration, not actual route/shadow evidence. |

Business Charts includes ECharts GL; the dashboard uses its existing open-source
plugin, not a custom plugin. A single 3D map contains both buildings and ground
cells so they share one camera. No paid maps, plugin installations, trials, Pages
or upgrades were enabled.

**98.8% of buildings use the documented default height**; the remainder use
floor-count-derived heights. Canopy imagery is from February-April 2020.
Changes to buildings, trees, footways and obstructions may not be represented.

Externally shared dashboards do not support these template-variable route
controls. The interactive URL requires Grafana access; the preserved historical
story is the no-login public link. This is not a promise of anonymous arbitrary
routing or unlimited Free-tier visitors.

## Validation and payload evidence

[10 different pairs at 08:00, 12:00 and 16:00](./interactive-route-tests.csv):
all 30 SQL cases passed shortest-route, least-exposure, weighted-counter,
5 m interval, shadow-frame and percentage checks. Invalid/same-place inputs are
explicitly rejected. The restricted refresh role successfully refreshed weather
and graph data. Public-story definitions remain unchanged on every publication.

The browser runner uses an isolated Chromium context with exact viewport sizes;
its credential remains in Node, is sent only to the personal origin, and is not
forwarded through redirects. No cookies, traces or auth headers are saved.
Screenshots and measured query responses are written to
`docs/screenshots/interactive/`. Run from `tests/browser` with the existing
Playwright environment: `node run-interactive.mjs`.

### Visual evidence

Each comparison puts the supplied **illustrative concept** beside actual
today-at-noon desktop and phone panel exports (the verified default-time
captures are preserved separately under `daylight/`). No routes, numbers or shadows were retouched.
The full grids stitch those exports using Grafana's actual panel layout.
Sticky platform chrome is omitted from panel exports, but not from overview
screenshots; no panel content is hidden.

| Chapter | Concept / desktop / phone comparison |
| --- | --- |
| 01 / The choice | [Comparison](./screenshots/interactive/chapter-1-comparison.png) |
| 02 / Walk replay | [Comparison](./screenshots/interactive/chapter-2-comparison.png) |
| 03 / Shadow clock | [Comparison](./screenshots/interactive/chapter-3-comparison.png) |
| 04 / The street | [Comparison](./screenshots/interactive/chapter-4-comparison.png) |
| 05 / How we know | [Comparison](./screenshots/interactive/chapter-5-comparison.png) |

Full noon layouts: [1920 px](./screenshots/interactive/1920-full-grid.png),
[1366 px](./screenshots/interactive/1366-full-grid.png),
[390 px](./screenshots/interactive/390-full-grid.png).
[Default-time dashboard overview](./screenshots/interactive/1920-overview.png).
[Replay at the completed walk](./screenshots/interactive/replay-complete.png).
[Machine-readable browser evidence](./screenshots/interactive/validation.json).

An additional **today at 12:00 IST** capture uses the same dashboard, not a new
dashboard or invented summer values:
[daylight map](./screenshots/interactive/daylight/1920-panel-2.png),
[daylight phone map](./screenshots/interactive/daylight/390-panel-2.png),
[completed daylight replay](./screenshots/interactive/daylight/replay-complete.png)
and [daylight validation](./screenshots/interactive/daylight/validation.json).
Both current-time and noon views passed all 29 panels at 1920, 1366 and 390 px.
The public backup's 35 panels also passed in fresh anonymous contexts.

The comparison exposed and corrected Canvas positioning, disappearing replay
graphics, the 3D camera/altitude mismatch, a departure chart using the wrong
time axis, missing text-valued departure statistics, mobile 3D framing,
clipped captions/footer and an over-wide bottom table. The result still does
**not** reproduce photorealistic concept art: the buildings and shade are real
model geometry, and the photo slot awaits your evidence.

### Ten-route test table

All figures below are **modelled direct-sun minutes: fastest → more shade**.
The CSV includes both walking times, shade percentages and query timings.
Identical place names can represent different named OSM objects; routing uses
their distinct IDs.

| Start → end | 08:00 IST | 12:00 IST | 16:00 IST | Result |
| --- | --- | --- | --- | --- |
| AG-DMS → Vidyodaya School Play Ground | 4.25 → 2.12 | 7.68 → 6.66 | 4.35 → 2.94 | PASS |
| Aalaiamman Koil → Vani Mahal | 2.05 → 0.49 | 4.37 → 3.57 | 2.53 → 1.20 | PASS |
| Agasthiyar Temple → Vani Mahal | 3.77 → 0.25 | 8.63 → 3.28 | 5.30 → 0.90 | PASS |
| Alaiamman Koil → Vanavil | 0.69 → 0.69 | 2.41 → 2.41 | 2.19 → 2.13 | PASS |
| Amman Temple → Vanavil | 0.56 → 0.56 | 0.83 → 0.83 | 0.33 → 0.33 | PASS |
| Bazullah road → Vanavil | 5.25 → 1.31 | 8.27 → 4.59 | 5.42 → 1.61 | PASS |
| Bus stop → Tirupathi Balaji Temple | 4.26 → 1.09 | 14.93 → 7.03 | 8.05 → 1.38 | PASS |
| Corporation Ground → Thirumalai Pillai Road | 3.96 → 0.19 | 7.63 → 3.28 | 4.95 → 0.86 | PASS |
| DMS → Teynampet Vegetable Market | 6.90 → 2.32 | 11.60 → 8.23 | 6.62 → 3.57 | PASS |
| DMS → T. Nagar Pondy Bazaar Big Bazaar | 4.69 → 2.70 | 9.64 → 8.51 | 5.20 → 4.40 | PASS |

Worker regression suite: **27 passed, 3 environment-dependent skips**, including
the prepared-next-day cache at a midnight/year boundary.
Real Neon routing is separately exercised by the 30 cases above. Browser
syntax checks also pass. Play/pause, pause stability, dragging to 100%, changing
the end landmark and choosing all three quick ranges were exercised with
actual browser actions; returned hourly weather rows were 2, 24 and 48.

The earlier integrated-browser captures are **not responsive acceptance**:
the host did not retain its requested widths, and its query instrumentation
reported zero bytes. Do not use those values as payload evidence.

Measured database size after preparing tomorrow: **80,470,016 bytes (~76.7 MiB)**.
There are 218,880 edge-hour rows across four complete dates and 960 shadow tiles.
Tomorrow's routing works and its three masks are distinct. The new shade
history is bounded; original historical retention is unchanged.

Planning estimate, not a Neon bill: budget 10 awake minutes/hour at 0.25 CU:
`720 hours/month × 10/60 × 0.25 = 30 CU-hours/month`.
Another 20 isolated viewer loads/day, each keeping compute awake for five minutes,
adds roughly 12.5 CU-hours/month before query execution. Approximately 43 CU-hours
is below the 100 CU-hour allowance, but actual usage and other workloads matter.
The current-time capture measured **345,748 bytes**, and the noon capture
**351,716 bytes**, each across **21 query responses**. Earlier daytime captures were about 387 kB;
the selected hour changes the street/tile payload. These are Grafana response
bytes, **not exact Neon wire egress or total browser assets**.
At 20 loads/day, the final query payload is about **0.207 GB/month**; allow a
separate **1 GB/month planning reserve** for worker reads and overhead and
monitor actual Neon usage against the 5 GB egress limit. Route/time changes
make additional queries. Query execution, longer browsing sessions and other
workloads can exceed the compute estimate. Do not extrapolate to unlimited visitors.
Using the noon payload instead gives about **0.211 GB/month** for those 600 loads.
The repository is public; its standard GitHub-hosted Actions runs are free.

### Credential handling

A browser transport exception printed the old dedicated Grafana service token
in local tool output. It was **revoked**, replacement access was verified, and
the replacement was written only to the existing ignored local environment
file. It expires after 30 days; publishing automation will need renewal then.
The browser runner now sanitizes credential-bearing transport errors and waits
for route callbacks before closing their context. No token, password, trace or
cookie export is included in this repository. Dashboard viewers sign in with
their own Grafana account; the weather workflow uses its existing restricted
Neon role, not this publishing token.

## Your street photo

Add **`docs/photos/interactive-exposed-street.jpg`**, your own real photo of the
chosen exposed stretch. Record location, direction and capture date in the photo
notes. The dashboard deliberately says **“Street photo · pending”** until a
separate photo update wires in verified field evidence.

**Modeled sun exposure · not safety advice.**
