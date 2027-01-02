# ShadeRoute: Same walk. Different sun.

The new public Golden Grot entry is a Grafana dashboard in the **personal**
`https://gowthamb1711.grafana.net` stack, in the ShadeRoute folder. Repository
source of truth: [`grafana/dashboards/shaderoute-same-walk.json`](../grafana/dashboards/shaderoute-same-walk.json).

- [Open the new dashboard without login](https://gowthamb1711.grafana.net/public-dashboards/b4bd3b0a4ff841cea7dc2ce2a9e0bf8a)
- [Open the preserved original public dashboard](https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68)
- The dashboard is fixed to the stored Chennai, 21 May 2026 replay; it has no
  template variables and auto-refresh is off.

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

The supplied concept images remain in the conversation as design references;
they were not edited or copied into the repository. These screenshots show the
implemented dashboard for direct comparison.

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
all 30 panels rendered; all 18 data-panel queries returned successfully with
nonempty results; no panel reported “No data” or a query error. Both basemaps
and all four public illustration image requests returned HTTP 200. The
chapter-05 phone footer was separately scrolled into view and verified.

The previous public share was checked again in a fresh unauthenticated Chromium
context: HTTP 200, dashboard UID `shaderoute-public`, all 29 panels present, and
no login prompt. Existing Cloud dashboards were also checked unchanged before
publishing the new dashboard.

Latest measured anonymous load:

| Device | Queries | Rows returned | Decoded query JSON | Transferred query bodies | Full HTTP transfer |
|---|---:|---:|---:|---:|---:|
| Desktop | 18 | 2,189 | 58,680 bytes | 42,530 bytes | 8,787,313 bytes |
| Phone | 18 | 2,189 | 58,680 bytes | 42,527 bytes | 3,790,261 bytes |

At 100 full dashboard loads/day, the transferred query-response proxy is about
4.1 MiB/day. This measures Grafana-to-browser responses, not Neon compute-hours
or billed Neon egress; full HTTP transfer also includes Grafana assets and map
tiles and varies with caching. The query payload is small and the dashboard has
no auto-refresh, but an exact Neon usage estimate cannot be inferred from these
browser measurements. The captured report is
[shaderoute-same-walk-payload.json](./screenshots/shaderoute-same-walk-payload.json).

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
