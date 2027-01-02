# ShadeRoute: public story acceptance

This report documents the preserved original public dashboard. For the current
**Same walk. Different sun.** entry, including today's forecast, comparison
with Aurora Chaser and the supplied concepts, see
[the current dashboard report](./SHADEROUTE_SAME_WALK.md).

Target: the Personal Golden Grot category. Only the personal Grafana Free stack
`https://gowthamb1711.grafana.net`, personal Neon and
`gowthamsandaka/shaderoute` are used. No paid feature, height-data purchase,
visitor account or location collection was added.

[Open the anonymous public dashboard](https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68).
The original share and datasource UID `fg90un5lo1iiof` are preserved.

## Before and after

| Evidence | Before | Latest public view |
|---|---|---|
| Desktop entry | [Earlier view](./screenshots/public-before/shaderoute-cloud-public-desktop.png) | [Latest viewport](./screenshots/shaderoute-cloud-public-desktop.png) |
| Phone entry | [Earlier view](./screenshots/public-before/shaderoute-cloud-public-mobile.png) | [Latest viewport](./screenshots/shaderoute-cloud-public-mobile.png) |
| Phone map | [Earlier view](./screenshots/public-before/shaderoute-cloud-public-mobile-map.png) | [Latest map](./screenshots/shaderoute-cloud-public-mobile-map.png) |
| Phone hourly chart | [Earlier view](./screenshots/public-before/shaderoute-cloud-public-mobile-chart.png) | [Latest chart](./screenshots/shaderoute-cloud-public-mobile-chart.png) |

Dedicated visible-panel captures avoid blank off-screen, virtualized tables in
full-page screenshots:
[question and walk key](./screenshots/shaderoute-cloud-public-mobile-question.png),
[headline](./screenshots/shaderoute-cloud-public-headline.png),
[shade evidence ring, desktop](./screenshots/public-sections/shaderoute-public-desktop-shade-evidence-park-to-valluvar-at-noon.png),
[shade evidence ring, phone](./screenshots/public-sections/shaderoute-public-phone-shade-evidence-park-to-valluvar-at-noon.png),
[noon decisions](./screenshots/shaderoute-cloud-public-table-0.png),
[best/avoid departures](./screenshots/shaderoute-cloud-public-table-1.png),
[all eight routes](./screenshots/shaderoute-cloud-public-table-2.png),
[shade clusters](./screenshots/shaderoute-cloud-public-table-3.png),
[Plant Here](./screenshots/shaderoute-cloud-public-table-4.png),
[sources](./screenshots/shaderoute-cloud-public-table-5.png) and
[coverage](./screenshots/shaderoute-cloud-public-table-6.png).

The page leads with the actual stored date and noon weather:
**Chennai, 21 May 2026 · feels like 47.7 °C.** Its story order is the question,
the verdict and evidence tiles, shade evidence, the large full-width route map,
the computed direct-sun-avoided headline, replay, shade/planting segments,
shadow clock, departure advice, science, imagery, proof placeholder, sources
and coverage.

Grafana's built-in text panel cannot query fields on this variable-free public
dashboard. A query-backed string stat supplies the dynamic date/temperature;
the adjacent sandboxed Markdown panel supplies the question and key. The
numbers are not hard-coded into the presentation.

The built-in CARTO light/no-label basemap removes POI/hospital labels, without
a paid key. Attribution remains visible. Four filtered map layers use
circle/triangle/square/star symbols for the four walks. All **2,943** modeled
samples and both route variants remain. Blue means shade; orange means direct
sun. One compact credit legend replaces four overlapping legends on phones.

## Computed noon result

**Shade routes cut direct sun by up to 41.4% at noon.**
Best walk: **Panagal Park to Valluvar Kottam**.

Calculation: `100 * (fastest sun minutes - shade sun minutes) / fastest sun minutes`.
This is a reduction in modeled direct-sun minutes, not a temperature or
shade-percentage reduction. Zero baselines and nonpositive savings do not
produce a misleading positive claim.

| Walk | Fastest / shade length | Noon sun: fastest / shade | Sun saved | Extra walking | Decision |
|---|---|---|---|---|---|
| Park to Natesan | 1.0 / 1.3 km | 7.0 / 6.9 min | 0.1 min | 3.1 min | No detour needed |
| Park to Valluvar | 2.1 / 2.1 km | 11.3 / 6.6 min | 4.7 min | 0.6 min | Shade-preferring |
| Metro to Natesan | 2.1 / 2.3 km | 13.5 / 11.8 min | 1.7 min | 2.9 min | Shade-preferring |
| Metro to Valluvar | 1.8 / 2.0 km | 14.6 / 10.2 min | 4.4 min | 2.6 min | Shade-preferring |

The **unrounded** saving determines the decision: less than one minute means
"No detour needed", including 0.9999 minutes; exactly one minute qualifies.
Distances are stored meters converted to km, with one decimal. Equal displayed
lengths can conceal a real short detour; extra walking uses unrounded values.

## Best and worst practical departures

Advice considers only sampled hours **08:00-17:00**, inclusive. At each hour it
first chooses the less-sunny route; the worst hour is the maximum of these
best-available exposures, not an artificially worse route. Temperature and
hot-sun exposure break ties before earlier departure/shorter route.

| Walk | Best departure | Best sun | Hour to avoid | Avoid-hour sun |
|---|---|---|---|---|
| Park to Natesan | 17:00 IST | 2.4 min | 12:00 IST | 6.9 min |
| Park to Valluvar | 17:00 IST | 2.6 min | 12:00 IST | 6.6 min |
| Metro to Natesan | 17:00 IST | 5.4 min | 12:00 IST | 11.8 min |
| Metro to Valluvar | 17:00 IST | 4.9 min | 12:00 IST | 10.2 min |

All four best departures select the shade route. These are modeled, sampled
hours, not a promise that walking at 17:00 is medically safe.
The charts retain all **13 hours, 06:00-18:00**, with side-by-side fastest/shade
sun-minute series and complete vertically rotated phone hour labels.
All 104 replay summaries have equal hot-sun and sun minutes; redundant hot-sun
series are omitted. Cloud validation rejects a changed replay where that
equality no longer holds, rather than silently hiding distinct exposure.
All 104 stored UV values are null, so the empty UV column is removed.

## Building-height dataset decision

No newly researched dataset was substituted and no model recomputation or
improved accuracy is claimed. The explicit limitation is:

**Building heights are estimated; tree shade uses 1 m canopy data.**

| Coverage measure | Before | After |
|---|---|---|
| Building footprints | 4,445 | 4,445 |
| Buildings using default estimated height | 98.80765% | 98.80765% |
| Buildings with recorded floor counts | 1.19235% | 1.19235% |
| Buildings with recorded OSM height | 0% | 0% |
| Valid canopy-grid coverage | 100% | 100% |

The floor-count-derived heights are also estimates, not surveyed heights.
The canopy source is native 1 m data resampled onto the model's 2 m grid;
valid coverage does not mean every location has a tree.

### Free, open candidates checked

- **Google Open Buildings 2.5D Temporal V1**:
  [official catalog](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1)
  and [producer FAQ](https://sites.research.google/gr/open-buildings/temporal/).
  Geographic scope includes India; exact individual Chennai-building coverage
  and accuracy were not validated. The 2016-2023 product has approximately 4 m
  effective resolution, delivered at 0.5 m, and modeled heights from 0-100 m.
  The producer permits a CC BY 4.0 or ODbL 1.0 license choice and public GCS
  downloads. It is not rejected for cost, missing India coverage or a mandatory
  Earth Engine signup. Reported 1.5 m height MAE was evaluated in North America,
  Europe and Japan, not Chennai. Roof displacement, uncertain presence and
  imagery/date alignment prevent treating it as validated individual height
  truth for this street-shadow model.
- **GHSL 2018 building height**:
  [JRC product catalog](https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_H).
  Global geographic scope includes Chennai; EC/JRC makes it open/free with reuse
  and acknowledgement terms. A 100 m cell contains average building height,
  not individual building heights. It is too coarse to assign reliable
  street-side heights in a 2 m shadow grid. The primary JRC site was temporarily
  unavailable; the official catalog supplied the verified product facts.

Coverage labels are now readable English, including "Buildings using estimated
height"; raw metric keys are not presented as user-facing labels.

## Validation and load

Personal service-token HTTP API publication saves only the changed public
dashboard in the ShadeRoute folder, then checks canonical read-back parity.
Main and health are unchanged. No Grafana Cloud MCP connector was exposed;
no employer context or cross-client token transfer was used.

| Public panel | Result |
|---|---|
| 1, dynamic Chennai/date/temperature | PASS, one stored-data row |
| 5, question and symbol key | PASS, rendered sandboxed text |
| 20, map | PASS, four targets, 2,943 rows |
| 4, noon headline | PASS, one computed row |
| 3, noon decision table | PASS, all four walks |
| 2, best/avoid table | PASS, all four walks |
| 11, Park to Natesan chart | PASS, 13 hours |
| 12, Park to Valluvar chart | PASS, 13 hours |
| 13, Metro to Natesan chart | PASS, 13 hours |
| 14, Metro to Valluvar chart | PASS, 13 hours |
| 21, route/weather detail | PASS, eight variants |
| 24, how we know | PASS, rendered sandboxed text |
| 22, sources | PASS, three recorded sources |
| 23, coverage | PASS, 12 recorded metrics |

Full Cloud acceptance covers **1,585 panel queries**, all **104** main
scenario/trip/hour selections, saved-source parity, datasource health
**Database Connection OK**, and three read-only actual-SQL fixtures for
sub-minute/exact-minute decisions and excluding misleading 06:00/18:00 advice.
All **12** credential-free hosting guards pass.

The shared Playwright health test uses fresh empty-cookie desktop/phone
contexts, no login or service token and no query Authorization headers.
It checks all 14 panels, all 12 anonymous query responses per viewport, map,
hero, both recommendation tables, actual visible cells, map-first ordering,
desktop table overflow and CARTO tile HTTP 200. Private main access is denied.
The phone's wide tables intentionally support sideways swiping.

Decoded public query JSON is **394,040 -> 394,289 bytes/load**: only 249 bytes
more (0.063%), while requests fall from 13 to 12. This presentation work does
not claim a further payload reduction. Compression/assets/cache vary; browser
traffic is not Neon's billed egress. See the
[before](./screenshots/public-before/shaderoute-cloud-public-payload.json) and
[after](./screenshots/public-after/shaderoute-cloud-public-payload.json) measurements.

The laptop application services stay stopped. Only the personal Grafana/Neon
services and existing GitHub three-hour refresh/six-hour health schedules are
needed. Free suspension, cold starts and quota limitations remain; this is not
an uptime SLA. Standby creation and award submission remain separate user actions.

### Hosted publication evidence

Latest source/screenshots commit: `c7077fd705400f3d12ba0e6040df4aa2e39bc88c`.

- [Current worker CI 53264013846](https://github.com/gowthamsandaka/shaderoute/actions/runs/53264013846):
  **PASS**, 23 worker tests passed, three intentional integration skips and all
  12 hosting-guard regressions passed.
- [Current anonymous public health 53264219579](https://github.com/gowthamsandaka/shaderoute/actions/runs/53264219579):
  **PASS** in 1m14s; all 29 panels and 23 anonymous query responses per viewport
  rendered on desktop and phone, with all 2,943 samples in both maps.

Earlier hosted proofs for the preceding presentation commit:

- [Public health 53167696826](https://github.com/gowthamsandaka/shaderoute/actions/runs/53167696826):
  **PASS**, 56-second job, anonymous desktop/phone browser acceptance in
  **28.0 seconds**. Each viewport had map 2,943 rows, hero 13 and both
  recommendation tables four rows. Screenshots/results were uploaded.
- [Worker/hosting CI 53167697166](https://github.com/gowthamsandaka/shaderoute/actions/runs/53167697166):
  **PASS**, fresh worker build, 23 worker tests passed, three intentional
  integration skips and all 12 hosting guards passed.
- [Monthly keep-alive 53167701067](https://github.com/gowthamsandaka/shaderoute/actions/runs/53167701067):
  **PASS**, all 12 public query panels returned data, auto-refresh OFF.
  Bot commit `79f1626` changed only the dated health record; local main was
  safely fast-forwarded before recording this evidence.

These are verified manual runs of the existing scheduled workflows, not claims
of observing a future scheduled firing or receiving a notification email.
All validation commands exited zero. Existing third-party deprecation warnings
are unchanged; no unrelated package/action upgrade was made.

## Expanded award presentation

The 29-panel public story now also contains:

- **Should I walk now?**: a colored, SQL-computed verdict with thresholds
  documented in `DECISIONS.md`.
- **Evidence tiles**: modeled feels-like, explicitly unavailable UV, noon sun
  elevation and direct-sun avoided.
- **Shade evidence ring**: separate blue shade (74.9%) and orange direct-sun
  (25.1%) slices for the selected noon route. It does not attribute shade
  separately to trees and buildings.
- **Walk replay**: native 13-hour fastest/shade sun-minute comparison, not a
  minute-by-minute animated walker or filling skin-exposure meter.
- **Shade clusters**: contiguous noon shade segments. The model does not
  identify a specific tree/building caster or street name.
- **Plant Here**: longest unshaded route segments at replay noon. The data does
  not rank hot-hour foot traffic or simulate the shade benefit of planting a
  new tree; no speculative shade-minutes-gained value is shown.
- **Shadow Clock**: native 13-hour shade/direct-sun bar, not a radial chart.
- **Watch shade move**: the project's 08:00, noon and 16:00 PNG masks, not a
  continuously animated 06:00–18:00 map.
- **Science**: sunrise/sunset, day length, model azimuth/elevation and shadow length.
- **Satellite**: Esri World Imagery beneath the own model points.
- **Proof on the street**: owner-photo placeholder and `docs/photos/` naming guide.
- **Grafana Pages**: unavailable from this personal stack; the public dashboard
  is the judges' link.

The personal stack does not expose Apache ECharts or Grafana Pages. Native
panels are used instead of installing an unverified plugin. The NASA GIBS
MODIS 8-day land-surface-temperature tile was verified as HTTP 200 and openly
available, but it is 1 km imagery and was not integrated as street heat. Esri
World Imagery loads on the public page and is marked as imagery, not a licensed
street-temperature dataset.

The latest anonymous browser test passed all 29 panels on desktop and phone,
with 23 public datasource query responses per viewport (one response can
contain multiple frames). Each load returned 635,184 decoded query bytes;
compressed query response bodies were 104,163 desktop / 104,016 phone bytes.
Full HTTP transfer was 6,876,206 desktop / 1,867,971 phone bytes, including
scripts, assets and tiles; it is not Neon egress. The route and satellite maps
each returned all 2,943 samples. The shade-cluster and unshaded-stretch distance
queries now select endpoints from only the matching shaded/unshaded run; the
anonymous test checks each reported distance against its sample span.
The shade evidence query returns separate numeric fields so the donut shows both
exposure categories, rather than a misleading single 100% slice.

The test now saves a fresh separate image for every public panel in each
viewport: [29 desktop and 29 phone panel screenshots](./screenshots/public-sections/).
