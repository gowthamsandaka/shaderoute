const field = context.panel.data.series[0]?.fields.find(f => f.name === 'payload');
if (!field || !field.values.length) throw new Error('Route payload unavailable');
const raw = field.values[0];
const d = typeof raw === 'string' ? JSON.parse(raw) : raw;
const exposedView = __EXPOSED__;
const cyan = '#49d9df', amber = '#ffbf61', ivory = '#f4eee2';
const fastest = d.routes.find(r => r.variant === 'fastest').points;
let longest = { length: 0, start: 0, end: 0 }, runStart = 0;
fastest.slice(0, -1).forEach((p, i) => {
  if (fastest[i + 1][2] <= p[2]) return;
  if (p[3]) runStart = i + 1;
  else {
    const length = fastest[i + 1][2] - fastest[runStart][2];
    if (length > longest.length) longest = { length, start: runStart, end: i + 1 };
  }
});
const markerIndex = Math.floor((longest.start + longest.end) / 2);
const points = exposedView && longest.length > 0 ? fastest.slice(longest.start, longest.end + 1) : d.routes.flatMap(r => r.points);
if (!points.length) throw new Error('No connected route samples');
const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
const pad = Math.max(0.0012, (Math.max(...xs) - Math.min(...xs)) * 0.15);
context.echarts.registerMap('shaderoute-coverage', {
  type: 'FeatureCollection',
  features: [{ type: 'Feature', properties: { name: 'Model coverage' }, geometry: d.coverage }, ...(d.buildings || [])]
});
const lineData = r => r.points.slice(0, -1).map((p, i) => ({
  coords: [p.slice(0, 2), r.points[i + 1].slice(0, 2)],
  name: `${r.variant === 'shade' ? 'More shade' : 'Fastest'} · ${p[3] ? 'modelled shade' : 'direct sun'}`,
  lineStyle: { color: p[3] ? cyan : amber }
}));
const series = d.routes.flatMap(r => [
  { type: 'lines', coordinateSystem: 'geo', geoIndex: 0, silent: true, z: 2,
    data: lineData(r).map(({ coords }) => ({ coords })), lineStyle: { color: ivory, width: 10, opacity: 0.7 } },
  { type: 'lines', coordinateSystem: 'geo', geoIndex: 0, z: 3, data: lineData(r),
    lineStyle: { width: 6, opacity: 1, type: r.variant === 'shade' ? 'dashed' : 'solid' } }
]);
series.unshift({
  type: 'lines', coordinateSystem: 'geo', geoIndex: 0, polyline: true, silent: true, z: 1,
  data: (d.network || []).map(coords => ({ coords })),
  lineStyle: { color: ivory, width: 1, opacity: 0.2 }
});
series.push({
  type: 'scatter', coordinateSystem: 'geo', geoIndex: 0, symbolSize: 16, z: 5,
  itemStyle: { color: ivory, borderColor: '#071525', borderWidth: 3 },
  label: { show: true, position: 'top', color: ivory, fontSize: 12, width: 170,
    overflow: 'truncate', formatter: p => p.name },
  data: [{ name: d.start.name, value: d.start.coordinate },
    { name: d.end.name, value: d.end.coordinate }]
}, {
  type: 'lines', coordinateSystem: 'geo', geoIndex: 1, polyline: true, silent: true,
  data: [{ coords: d.coverage.coordinates[0] }],
  lineStyle: { color: ivory, width: 2, type: 'dashed', opacity: 0.8 }
}, {
  type: 'lines', coordinateSystem: 'geo', geoIndex: 1,
  data: d.routes.map(r => ({ coords: r.points.map(p => p.slice(0, 2)), polyline: true })),
  polyline: true, lineStyle: { color: cyan, width: 2, opacity: 1 }
});
if (exposedView && longest.length > 0) series.push({
  type: 'scatter', coordinateSystem: 'geo', symbol: 'pin', symbolSize: 40, z: 9,
  itemStyle: { color: amber },
  label: { show: true, position: 'top', color: ivory, fontSize: 13, formatter: '01 · Exposed stretch' },
  data: [{ value: fastest[markerIndex].slice(0, 2) }]
});
const width = context.panel.chart.getWidth();
const ribbon = [];
if (exposedView) {
  fastest.slice(0, -1).forEach((p, i) => {
    const span = fastest[i + 1][2] - p[2];
    if (span > 0) ribbon.push({ type: 'rect', left: 24 + p[2] / fastest.at(-1)[2] * (width - 48),
      bottom: 68, shape: { width: Math.max(0.5, span / fastest.at(-1)[2] * (width - 48)), height: 13 },
      style: { fill: p[3] ? cyan : amber } });
  });
  ribbon.push({ type: 'text', left: 24, bottom: 98,
    style: { text: width < 600
      ? `Shade ribbon · ${longest.length > 0 ? "you're here ↓" : 'no exposed stretch this hour'}`
      : `Shade along the walk · ${longest.length > 0 ? "You're here ↓ at the exposed stretch" : 'No exposed stretch at this hour'}`, fill: ivory, font: '11px sans-serif' } });
  if (longest.length > 0) ribbon.push({ type: 'line',
    shape: { x1: 24 + fastest[markerIndex][2] / fastest.at(-1)[2] * (width - 48), y1: context.panel.chart.getHeight() - 88,
      x2: 24 + fastest[markerIndex][2] / fastest.at(-1)[2] * (width - 48), y2: context.panel.chart.getHeight() - 62 },
    style: { stroke: ivory, lineWidth: 3 } });
}
return {
  backgroundColor: '#071525', animation: false,
  aria: { enabled: true, label: { description: `Both walking routes: ${d.start.name} to ${d.end.name}. Cyan is geometric shade; amber is direct sun.` } },
  tooltip: { trigger: 'item' },
  geo: [{
    map: 'shaderoute-coverage', roam: true, left: 18, right: 18, top: 75, bottom: exposedView ? 125 : 65,
    boundingCoords: [[Math.min(...xs) - pad, Math.max(...ys) + pad],
      [Math.max(...xs) + pad, Math.min(...ys) - pad]],
    itemStyle: { areaColor: '#0c2136', borderColor: ivory, borderType: 'dashed' },
    emphasis: { disabled: true }
  }, {
    map: 'shaderoute-coverage', roam: false, right: 18, top: 72,
    width: width < 600 ? 85 : 130, height: width < 600 ? 100 : 155,
    itemStyle: { areaColor: '#071525', borderColor: ivory, borderType: 'dashed' },
    emphasis: { disabled: true }, silent: true
  }],
  graphic: [
    { type: 'text', left: 24, top: 20, style: { text: exposedView ? '04 / THE STREET' : '01 / THE CHOICE', fill: cyan, font: '600 13px sans-serif' } },
    { type: 'text', left: 24, top: 43, style: { text: exposedView ? `${(longest.length / 80).toFixed(1)} min · longest exposed stretch` : `Both routes · ${d.departure} IST`, fill: ivory, font: `${width < 600 ? 14 : 18}px sans-serif` } },
    { type: 'text', left: 24, bottom: 36, style: { text: 'CYAN · SHADE     AMBER · SUN', fill: ivory, font: '12px sans-serif' } },
    { type: 'text', left: 24, bottom: 15, style: { text: width < 600 ? 'Pan / zoom · network estimates · inset = coverage' : 'Solid fastest · dashed more shade · inset = coverage · pan / zoom · network estimates', fill: ivory, font: '11px sans-serif' } },
    ...ribbon
  ].map(element => ({ ...element, z: 100 })), series
};
