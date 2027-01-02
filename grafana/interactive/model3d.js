const field = context.panel.data.series[0]?.fields.find(f => f.name === 'payload');
if (!field || !field.values.length) throw new Error('3D model data unavailable');
const raw = field.values[0];
const d = typeof raw === 'string' ? JSON.parse(raw) : raw;
if (d.frames?.length !== 3 || !d.buildings.length) throw new Error('3D view needs three real shadow grids and nearby OSM buildings');
const mapName = `shaderoute-buildings-${d.edge_id}`;
const reference = d.frames[0];
const features = d.buildings.map(b => ({
  type: 'Feature', properties: { name: String(b.id) }, geometry: b.geometry
}));
const cells = [];
for (let row = 0; row < reference.height; row += 4) for (let col = 0; col < reference.width; col += 4) {
  const left = d.bounds[0] + col / reference.width * (d.bounds[2] - d.bounds[0]);
  const right = d.bounds[0] + Math.min(col + 4, reference.width) / reference.width * (d.bounds[2] - d.bounds[0]);
  const top = d.bounds[3] - row / reference.height * (d.bounds[3] - d.bounds[1]);
  const bottom = d.bounds[3] - Math.min(row + 4, reference.height) / reference.height * (d.bounds[3] - d.bounds[1]);
  const name = `ground-${row}-${col}`;
  features.push({ type: 'Feature', properties: { name }, geometry: {
    type: 'Polygon', coordinates: [[[left, bottom], [right, bottom], [right, top], [left, top], [left, bottom]]]
  } });
  cells.push({ name, index: row * reference.width + col });
}
context.echarts.registerMap(mapName, { type: 'FeatureCollection', features });
const coordinates = [];
const collect = c => {
  if (typeof c[0] === 'number') coordinates.push(c);
  else c.forEach(collect);
};
features.forEach(f => collect(f.geometry.coordinates));
const xs = coordinates.map(p => p[0]), ys = coordinates.map(p => p[1]);
const boxWidth = reference.width * 2 * (Math.max(...xs) - Math.min(...xs)) / (d.bounds[2] - d.bounds[0]);
const boxDepth = reference.height * 2 * (Math.max(...ys) - Math.min(...ys)) / (d.bounds[3] - d.bounds[1]);
const frames = d.frames.map(f => ({
  title: { text: `Rendered from ShadeRoute model\n${String(f.hour).padStart(2, '0')}:00 IST` },
  series: [{ data: d.buildings.map(b => ({
    name: String(b.id), height: b.height, value: b.height,
    itemStyle: { color: '#d9e6ee', borderColor: '#071525', borderWidth: 0.5 }
  })).concat(cells.map(c => ({
    name: c.name, height: 0, value: 0,
    itemStyle: { color: f.bits[c.index] === '1' ? '#49d9df' : '#ffbf61', borderWidth: 0 }
  }))) }]
}));
return {
  baseOption: {
    backgroundColor: '#071525', animation: false,
    title: { left: 20, top: 15, textStyle: { color: '#f4eee2', fontSize: 18 },
      subtext: 'Drag to orbit · scroll to zoom\nOSM footprints / model heights · ground preview 8 m\nCanopy in shadows, not individual 3D trees',
      subtextStyle: { color: '#49d9df', fontSize: 11 } },
    aria: { enabled: true, description: 'Real OSM buildings extruded by model heights and date-specific shade ground samples. Graphics lighting is illustrative, not the shade calculation.' },
    timeline: { axisType: 'category', autoPlay: false, bottom: 10, left: 30, right: 30,
      data: ['08:00', '12:00', '16:00'], currentIndex: 1, label: { color: '#f4eee2' },
      controlStyle: { showPlayBtn: false, color: '#f4eee2', borderColor: '#f4eee2' },
      lineStyle: { color: '#f4eee2' }, progress: { lineStyle: { color: '#49d9df' }, itemStyle: { color: '#49d9df' } },
      checkpointStyle: { color: '#49d9df' }, itemStyle: { color: '#49d9df' } },
    series: [{
      type: 'map3D', map: mapName, shading: 'lambert', regionHeight: 0,
      boxWidth, boxDepth, boxHeight: 65,
      viewControl: { alpha: 48, beta: 18, distance: context.panel.chart.getWidth() < 600 ? 900 : 550,
        minDistance: 180, maxDistance: 1800 },
      light: { main: { intensity: 0.6, shadow: false }, ambient: { intensity: 0.4 } },
      itemStyle: { opacity: 1, borderWidth: 0 }, data: []
    }]
  }, options: frames
};
