# Golden Grot Awards 2027 submission pack

## 100-word project summary

ShadeRoute turns Chennai walking routes into a shade decision. It
combines OpenStreetMap walking networks and buildings, Meta/WRI canopy
height imagery, pvlib sun geometry, and archived Open-Meteo weather in Neon
PostGIS. A free public Grafana dashboard answers whether to leave now, compares
fastest and shade routes, identifies best and worst departure hours,
replays the model by hour, finds modelled shade clusters and ranks unshaded
noon stretches for investigation. It does not simulate a new tree's impact.
It keeps uncertainty visible: UV and building heights are not invented. The
result is a story for a walker, not a medical or safety
guarantee.

## 300-word project description

Chennai walking decisions usually treat a route as only a distance problem.
ShadeRoute asks a more useful question: where is direct sun, and how much longer
is the cooler-looking path? It converts OpenStreetMap walking graphs, building
footprints, public 1 m canopy-height imagery, local sun geometry and archived
weather into route-level shade estimates. The model stores five-metre route
samples and hourly shade states in Neon PostGIS, then Grafana publishes a fixed
2026 summer replay without login.

The dashboard opens with a clear question and a large, data-backed verdict,
reported noon feels-like value, sun elevation and shade/direct-sun evidence ring. It then
shows the four walks on a clean map, a replay strip, shade
clusters, planting candidates and a 13-hour shadow clock. A practical advice
table compares 08:00–17:00 departures and identifies the worst hour; a separate
noon table treats a saving below one minute as “No detour needed.” Real route
lengths and extra walking time are not hidden.

Its uniqueness is the combination of ShadeRoute’s own shadow model with an
emotional, map-first story and useful decisions. The Hero Trees/Plant Here
concept is deliberately bounded: the model can rank shaded or unshaded noon
segments, but it cannot name a specific tree or building caster because
source-attribution data is not stored, and it does not simulate a new tree.
That prevents false attribution. It also rejects
unvalidated building-height replacements: 98.81% of buildings use estimated
height, clearly shown in the coverage panel.

Grafana provides the public story, native maps, charts, tables and evidence
tiles. PostgreSQL is the model source, Neon makes it laptop-independent and
GitHub Actions refreshes and anonymously checks the public page. The project
uses personal accounts and free tiers only. Results are estimates, not observed
street temperatures or medical advice.
All panel data is publicly queryable without login.
It models one selected summer replay.

## Submission links

- Public dashboard: https://gowthamb1711.grafana.net/public-dashboards/054a7ba9ad22437ca28d13b9cc27ce68
- GitHub repository: https://github.com/gowthamsandaka/shaderoute
- Grafana Pages: unavailable in the personal stack; the public dashboard is the
  judges' link.
- Submission report: [PUBLIC_STORY.md](./PUBLIC_STORY.md)

## Demo video script

### 2–3 minute timing

**0:00–0:20 — Problem**

- SAY: “Chennai walks are usually compared by distance. ShadeRoute compares the
  same walks by modeled direct sun.”
- DO: Open the public dashboard full-screen. Point to the Chennai question.

**0:20–0:50 — Verdict**

- SAY: “The verdict is calculated from the replay, not typed into the panel.
  At this noon, the shade route is recommended.”
- DO: Scroll from the colored verdict through feels-like, sun elevation and
  direct-sun avoided. Click the shade evidence ring.

**0:50–1:20 — Map**

- SAY: “The map shows all four walks and both route variants. Blue is modeled
  shade; orange is direct sun.”
- DO: Open the clean map, hover several route points, switch to the satellite
  view and return to the model map.

**1:20–1:45 — Replay and timing**

- SAY: “The replay view compares fastest and shade direct-sun minutes across
  the 13-hour replay.”
- DO: Show the replay strip, Shadow Clock, and 17:00/12:00 best-worst table.

**1:45–2:10 — Shade and planting**

- SAY: “We can rank modeled shade clusters and unshaded stretches, but we do
  not identify a named tree or building, or simulate a new tree's impact.”
- DO: Open Shade clusters and Plant Here. Read the longest unshaded stretch
  and explain that it is a noon candidate, not a modeled planting benefit.

**2:10–2:35 — Honesty and science**

- SAY: “The dashboard shows estimated building heights, 1 m canopy data,
  missing UV and the replay date.”
- DO: Scroll to the science card, sources and coverage table.

**2:35–2:50 — Close**

- SAY: “ShadeRoute is a laptop-independent public experiment that helps a
  walker ask where the shade is and whether the detour is worth it.”
- DO: Return to the public link and show the GitHub submission link.
