const field = context.panel.data.series[0]?.fields.find(f => f.name === 'payload');
if (!field || !field.values.length) throw new Error('Replay data unavailable');
const raw = field.values[0];
const d = typeof raw === 'string' ? JSON.parse(raw) : raw;
const variant = '__VARIANT__';
const route = d.routes.find(r => r.variant === variant);
const summary = d.summary.find(s => s.variant === variant);
if (!route?.points.length || !summary) throw new Error('Route samples unavailable');
const pts = route.points, total = pts.at(-1)[2];
const cyan = '#49d9df', amber = '#ffbf61', ivory = '#f4eee2';
const width = context.panel.chart.getWidth();
const height = context.panel.chart.getHeight();
const minLon = Math.min(...pts.map(p => p[0])), minLat = Math.min(...pts.map(p => p[1]));
const coords = pts.map(p => [(p[0] - minLon) * Math.cos(minLat * Math.PI / 180) * 111320,
  (p[1] - minLat) * 111320]);
const maxX = Math.max(30, ...coords.map(p => p[0])), maxY = Math.max(30, ...coords.map(p => p[1]));
const scale = Math.min((width - 60) / maxX, (height - 220) / maxY);
const graphics = [
  { type: 'text', left: 24, top: 14, style: { text: variant === 'shade' ? 'MORE SHADE' : 'FASTEST', fill: variant === 'shade' ? cyan : amber, font: '600 15px sans-serif' } },
  { type: 'text', right: 24, top: 15, style: { text: `${summary.shade_pct.toFixed(1)}% shade`, fill: cyan, font: '14px sans-serif' } },
  { type: 'text', left: 24, top: 41, style: { text: `${summary.sun_minutes.toFixed(1)} min sun · network walk`, fill: ivory, font: `${width < 500 ? 21 : 27}px sans-serif` } },
  { id: 'counter', type: 'text', left: 24, top: 78, style: { text: '0.0 min sun so far', fill: ivory, font: '17px sans-serif' } },
  { type: 'text', left: 24, bottom: 75, style: { text: 'Shade ribbon · 5 m samples', fill: ivory, font: '12px sans-serif' } }
];
pts.slice(0, -1).forEach((p, i) => {
  const span = pts[i + 1][2] - p[2];
  if (span > 0) graphics.push({ type: 'rect', left: 24 + p[2] / total * (width - 48),
    bottom: 56, shape: { width: Math.max(0.5, span / total * (width - 48)), height: 13 },
    style: { fill: p[3] ? cyan : amber }, silent: true });
});
const segments = pts.slice(0, -1).map((p, i) => [coords[i][0], coords[i][1],
  coords[i + 1][0], coords[i + 1][1], p[3]]);
const segmentSeries = {
  type: 'custom', silent: true, data: segments,
  renderItem: (params, api) => {
    const a = api.coord([api.value(0), api.value(1)]), b = api.coord([api.value(2), api.value(3)]);
    return { type: 'group', children: [
      { type: 'line', shape: { x1: a[0], y1: a[1], x2: b[0], y2: b[1] }, style: { stroke: ivory, lineWidth: 8 } },
      { type: 'line', shape: { x1: a[0], y1: a[1], x2: b[0], y2: b[1] }, style: { stroke: api.value(4) ? cyan : amber, lineWidth: 5 } }
    ] };
  }
};
function progressAt(distance) {
  let sun = 0, index = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const span = Math.max(0, Math.min(distance, pts[i + 1][2]) - pts[i][2]);
    if (!pts[i][3]) sun += span / 80;
    if (pts[i][2] <= distance) index = i;
  }
  const end = pts[index + 1], start = pts[index];
  const fraction = end[2] > start[2] ? Math.max(0, Math.min(1, (distance - start[2]) / (end[2] - start[2]))) : 0;
  return { sun, coordinate: coords[index].map((v, axis) => v + (coords[index + 1][axis] - v) * fraction),
    color: start[3] ? cyan : amber };
}
const frames = Array.from({ length: 101 }, (_, index) => {
  const state = progressAt(total * index / 100);
  return {
    aria: { enabled: true, label: { description: `${variant} replay, ${index}% of walk, ${state.sun.toFixed(1)} minutes of modelled sun so far.` } },
    graphic: graphics.map(g => g.id === 'counter' ? { ...g,
      style: { ...g.style, text: `${state.sun.toFixed(1)} min sun so far · ${index}%` } } : g),
    series: [{}, { data: [{ value: state.coordinate, itemStyle: { color: state.color } }] }]
  };
});
if (Math.abs(progressAt(total).sun - summary.sun_minutes) > 0.0001) throw new Error('Replay sun counter does not match weighted route total');
return {
  baseOption: {
    backgroundColor: '#071525', animationDurationUpdate: 190,
    aria: { enabled: true },
    timeline: { axisType: 'category', autoPlay: false, playInterval: 200, loop: false,
      bottom: 3, left: 24, right: 24, data: Array.from({ length: 101 }, (_, i) => i),
      label: { show: false }, symbol: 'none', lineStyle: { color: ivory }, itemStyle: { color: cyan },
      checkpointStyle: { color: cyan }, controlStyle: { color: ivory, borderColor: ivory },
      progress: { lineStyle: { color: cyan }, itemStyle: { color: cyan } },
      tooltip: { formatter: p => `${p.name}% of the walk` } },
    grid: { left: (width - maxX * scale) / 2, top: 120, width: maxX * scale, height: maxY * scale },
    xAxis: { show: false, min: 0, max: maxX }, yAxis: { show: false, min: 0, max: maxY },
    graphic: graphics,
    series: [segmentSeries, { type: 'scatter', symbol: 'path://M0,-12a4,4,0,1,1,0,8a4,4,0,1,1,0,-8M-6,0L0,-3L6,0L2,5L6,12L1,12L-1,7L-4,12L-8,12L-3,3Z',
      symbolSize: 26, z: 10, itemStyle: { color: cyan, borderColor: ivory, borderWidth: 2 },
      data: [coords[0]] }]
  }, options: frames
};
