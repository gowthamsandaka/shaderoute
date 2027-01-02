# ShadeRoute: Same walk. Different sun.

The existing public Golden Grot entry is a Grafana dashboard in the **personal**
`https://gowthamb1711.grafana.net` stack, in the ShadeRoute folder. Repository
source of truth: [`grafana/dashboards/shaderoute-same-walk.json`](../grafana/dashboards/shaderoute-same-walk.json).

- [Open the dashboard without login](https://gowthamb1711.grafana.net/public-dashboards/b4bd3b0a4ff841cea7dc2ce2a9e0bf8a)
- [Open the preserved original public dashboard](https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68)
- The opening section uses today's stored forecast and remaining modeled
  departures. The five-chapter evidence story underneath uses the fixed
  Chennai, 21 May 2026 replay. No template variables; auto-refresh is off.

## Comparison with Aurora Chaser and the previous ShadeRoute

![Reference, previous ShadeRoute and revised same dashboard](./screenshots/aurora-vs-shaderoute-comparison.png)

The comparison was performed against the live public reference and its
publicly exposed dashboard metadata, not just the supplied screenshot.
[Aurora Chaser reference](https://madem.grafana.net/public-dashboards/a8fbc66ef2cc47bfa7cd76aa2553af1c)
was inspected read-only; no reference dashboard or datasource was changed.

| Area | Aurora Chaser reference | Previous ShadeRoute | Revised same ShadeRoute |
|---|---|---|---|
| First question | Current aurora decision with current signal cards | One summer walk and fixed noon values | Today's forecast, fetch time and lowest-sun departure ahead, then the clearly separated summer story |
| Visual hierarchy | Large graphic headline, strong colored cards, custom charts | Default headings and large standard stats | Styled navy/ivory chapter banners, cyan/amber accents and more compact method illustration |
| Data | Several space/weather feeds, 1-minute page refresh | Historical replay only in the public story | Current stored forecast and today's route models; 3-hour requested refresh with a 6-hour stale threshold |
| Decision usefulness | Go/no-go evidence, correlations and forecasts | Fixed featured walk plus other-walk noon table | Remaining-departure comparison across all four real modeled journeys |
| Maps and imagery | ECharts regional map, sun/aurora images, moon illustration and webcam embeds | Satellite route samples and three mask-state maps | Preserved real route geometry, same-segment masks and pending field-photo evidence |
| Public input | Author's metadata explicitly says location variables were removed because public dashboards do not support them | No public input | No invented route picker; the limitation is exposed inside the dashboard |
| Arbitrary routes | Not a routing application | Four configured journeys | Still four configured journeys; a routing service and input UI remain unbuilt |

Reference screenshots:
[desktop](./screenshots/aurora-chaser-reference-desktop.png),
[map panel](./screenshots/aurora-chaser-reference-map.png),
[phone](./screenshots/aurora-chaser-reference-phone.png).
Previous ShadeRoute:
[desktop](./screenshots/shaderoute-before-revision-desktop.png),
[phone](./screenshots/shaderoute-before-revision-phone.png).

**Conclusion:** the previous dashboard did not satisfy the requested
current-data, app-like usefulness. The revision fixes the missing current-data
surface and improves presentation, but it is not an arbitrary route planner
and no measurable “10× better” claim is made. More gauges or unrelated imagery
alone would not fix the missing routing capability.

The model's walking graph and height grid exist, but the hosted refresh job
explicitly recomputes only existing routes and refuses to rebuild them. There
is no public input/API service to accept new endpoints, validate model bounds,
compute route alternatives and return new shade samples. That is the actual
remaining product gap, not a hidden Grafana setting. Any such application
would need bounded public queries, request limits, model coverage validation,
an independently hosted compute service, and an honest error for unsupported
locations; the present dashboard does not claim those capabilities.

## Comparison with the four supplied concepts

All four supplied design references were inspected. Their idealized streets,
shadows, glowing route strokes and walker are not evidence of this real route.

| Concept | What matches | What still differs |
|---|---|---|
| Storyboard and mobile frames | Five chapter labels/order, cyan/amber model colors, stat values, route map, field-photo slot and source/licence cards | Grafana stacks a scrolling dashboard rather than presenting five app screens; no arbitrary route search |
| Three-screen choice/replay/clock | Real two-route samples, direct-sun totals, shade ribbons, three same-segment views and departure comparison | No full-bleed 3D city, glowing walker or play/scrub control; masks classify route samples rather than entire building shadows |
| Street concept | Computed longest exposed stretch, map, 75 m callout, highlighted sample ribbon and pending-photo slot | The concept's rendered street image is not substituted for a real field photo or real shadow render |
| Method concept | The supplied high-quality method illustration is now shown explicitly as a **Model illustration**, with functional source/licence cards beside it and the real estimated-height percentage below | The illustration's drawn routes, shadows and embedded button are part of a static design image, not live model geometry or working app controls |

The supplied method image was copied unchanged to
[shaderoute-method-concept.png](./images/shaderoute-method-concept.png) and
published before Grafana referenced it. It is labelled **“supplied design
concept, not real route geometry, model output or field evidence”**. The
original attachments were not edited.

## Chapter screenshots

The mobile captures are narrow 390 px views, scrolled to each chapter. The
separate final phone capture shows the complete safety footer, which falls
below the first chapter-05 viewport.

| Chapter | Desktop | Phone |
|---|---|---|
| 01 · The Choice | [Screenshot](./screenshots/shaderoute-same-walk-desktop-01.png) | [Screenshot](./screenshots/shaderoute-same-walk-phone-01.png) |
| 02 · Walk Replay | [Screenshot](./screenshots/shaderoute-same-walk-desktop-02.png) | [Screenshot](./screenshots/shaderoute-same-walk-phone-02.png) |
| 03 · Shadow Clock | [Screenshot](./screenshots/shaderoute-same-walk-desktop-03.png) | [Screenshot](./screenshots/shaderoute-same-walk-phone-03.png) |
| 04 · The Street | [Screenshot](./screenshots/shaderoute-same-walk-desktop-04.png) | [Screenshot](./screenshots/shaderoute-same-walk-phone-04.png) |
| 05 · How We Know | [Screenshot](./screenshots/shaderoute-same-walk-desktop-05.png) | [Screenshot](./screenshots/shaderoute-same-walk-phone-05.png) · [footer](./screenshots/shaderoute-same-walk-phone-05-footer.png) |

The other supplied concept images remain in the conversation as design
references. These screenshots show the implemented dashboard for direct comparison.

## What is data-backed

All dashboard numbers, route samples, exposure ribbons, departure values, masks,
and the exposed-run location come from the `shaderoute-postgres` Neon datasource
(UID `fg90un5lo1iiof`). No sample routes or values were fabricated.

- **01 · The Choice:** at 12:00 IST, the featured shade-preferring route models
  4.7 fewer direct-sun minutes for 0.6 extra walking minutes; stored feels-like
  temperature is 47.7 °C. Both routes use the actual route samples. The free
  Esri World Imagery basemap and OpenStreetMap basemap loaded on the anonymous
  public page. Grafana renders the start/end dots but not their text on-map;
  the map title clearly labels the direction, **Panagal Park (start) →
  Valluvar Kottam (finish)**, and the route legend distinguishes both choices.
  Above the archive, three current-data cards show the applicable forecast
  hour/fetch timestamp, apparent temperature, and lowest-sun future whole-hour
  departure for the featured walk. Today's four-journey table ranks departures
  from the next whole hour through 17:00. Missing/stale/incomplete model pairs
  produce “Not evaluated”, not fabricated savings. The detour decision uses
  the unrounded one-minute saving threshold.
- **02 · Walk Replay:** full-walk modeled direct sun is 11.3 minutes on the
  fastest route and 6.6 minutes on the shade-preferring route. The cyan/amber
  ribbons are the stored 5 m shade samples.
- **03 · Shadow Clock:** the three maps use the same real 75 m exposed run
  (samples 16–31) at 08:00, 12:00 and 16:00. The departure chart uses both
  stored routes from 06:00–18:00. Among 08:00–17:00, the best stored result is
  17:00 on the shade route (2.6 sun minutes); the worst is 12:00 on the fastest
  route (11.3 sun minutes). The sun arc is explicitly marked schematic, not to
  scale.
- **04 · The Street:** the longest noon exposed run and its 75 m length are
  computed from the shade samples. The field-photo panel remains **Street
  photo · pending**; add a public-safe, consented photo at
  `docs/photos/panagal-valluvar-12-noon-north.jpg`. No illustrative street
  image is presented as field evidence.
- **05 · How We Know:** source cards identify OpenStreetMap (ODbL 1.0),
  Meta/WRI canopy (CC BY 4.0), and Open-Meteo archive (CC BY 4.0). The live
  coverage query reports **98.8%** of building heights use the model's
  estimated default. The page states **“Most building heights are estimated”**
  and ends with **“Modeled sun exposure · not safety advice”**.

## Public and free-tier verification

A fresh anonymous browser test passed on desktop and a 390 px phone viewport:
all 35 panels rendered; all 22 data-panel queries returned successfully with
nonempty results; no panel reported “No data” or a query error. Both basemaps
and all four public illustration image requests returned HTTP 200. The
chapter-05 phone footer was separately scrolled into view and verified.

The previous public share was checked again before this revision in a fresh
unauthenticated Chromium context: HTTP 200, dashboard UID `shaderoute-public`, all 29 panels present, and
no login prompt. Existing Cloud dashboards were also checked unchanged before
publishing the new dashboard.

Latest measured anonymous load:

| Device | Queries | Rows returned | Decoded query JSON | Transferred query bodies | Full HTTP transfer |
|---|---:|---:|---:|---:|---:|
| Desktop | 22 | 2,196 | 60,344 bytes | 48,588 bytes | 10,344,251 bytes |
| Phone | 22 | 2,196 | 60,344 bytes | 48,533 bytes | 3,689,748 bytes |

At 100 full dashboard loads/day, the transferred query-response proxy is about
4.6 MiB/day. This measures Grafana-to-browser responses, not Neon compute-hours
or billed Neon egress; full HTTP transfer also includes Grafana assets and map
tiles and varies with caching. The query payload is small and the dashboard has
no auto-refresh, but an exact Neon usage estimate cannot be inferred from these
browser measurements. The captured report is
[shaderoute-same-walk-payload.json](./screenshots/shaderoute-same-walk-payload.json).

Direct read-only Neon validation passed all 26 SQL targets. Eight additional
actual-SQL fixtures exercised fresh/stale/missing forecast data and missing
route models; missing data never became a current forecast or zero exposure.
The browser test checks the four distinct live-table journeys, unavailable
states, practical departure hours, and unclipped headline/route-capability
disclosure on desktop and phone.
The source-card licence links were also checked to fit inside their public
panel iframes at both widths. The concept illustration is 1,664,827 bytes,
served by GitHub rather than Neon; this adds asset traffic, not SQL payload.

## Design adaptations and limitations

The implementation keeps the requested chapter order, navy/ivory palette, cyan
shade, amber direct sun, large stat tiles, stacked phone layout, route replay
ribbons, three same-segment clock views, exposed-stretch callout, pending photo
slot, source/licence cards, estimated-height percentage and safety footer.
Chapter 01's title labels the route endpoints because the built-in public
Geomap draws the real endpoint markers but does not reliably render their
text labels. The satellite tiles are from the free Esri imagery service and
remain subject to its availability and terms.

Grafana's built-in public panels do not provide a reliable animated walker with
play/scrub controls, so the dashboard uses the real, hoverable 5 m samples
instead and says that the replay is not animated. The three shadow-clock maps
show route-sample mask states, not full-building shadow renders. The fixed
historical story is not an arbitrary live route builder; the separate existing
main dashboard remains unchanged for the broader route/weather view. A field
photo and a live user-controlled route selector were not supplied or added.
Only `shaderoute-same-walk` was updated; its UID and public URL are unchanged.
