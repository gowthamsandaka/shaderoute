const field = context.panel.data.series[0]?.fields.find(f => f.name === 'payload');
if (!field || !field.values.length) throw new Error('Shadow grid unavailable');
const raw = field.values[0];
const d = typeof raw === 'string' ? JSON.parse(raw) : raw;
const frame = d.frames?.find(f => f.hour === __HOUR__);
if (!frame || frame.bits.length !== frame.width * frame.height) throw new Error('Incomplete true 2 m shadow tile');
const image = document.createElement('canvas');
image.width = frame.width; image.height = frame.height;
const brush = image.getContext('2d');
if (!brush) throw new Error('Browser cannot render the shadow grid');
const pixels = brush.createImageData(frame.width, frame.height);
for (let i = 0; i < frame.bits.length; i++) {
  const c = frame.bits[i] === '1' ? [73, 217, 223] : [255, 191, 97];
  pixels.data.set([...c, 255], i * 4);
}
brush.putImageData(pixels, 0, 0);
const w = context.panel.chart.getWidth(), h = context.panel.chart.getHeight();
const size = Math.min(w - 48, h - 105);
const lonToX = lon => (lon - d.bounds[0]) / (d.bounds[2] - d.bounds[0]) * size;
const latToY = lat => (d.bounds[3] - lat) / (d.bounds[3] - d.bounds[1]) * size;
const line = d.street.coordinates.map(p => [lonToX(p[0]), latToY(p[1])]);
const sunAngle = frame.elevation * Math.PI / 180, arcX = w - 74, arcY = 51;
return {
  backgroundColor: '#071525', animation: false,
  aria: { enabled: true, description: `Street ${d.edge_id}, ${frame.hour}:00 IST, actual ShadeRoute geometric shadow mask, ${frame.elevation.toFixed(1)} degrees sun elevation.` },
  graphic: [
    { type: 'arc', shape: { cx: arcX, cy: arcY, r: 29, startAngle: Math.PI, endAngle: Math.PI * 2 },
      style: { stroke: '#f4eee2', lineWidth: 1, fill: 'transparent' } },
    { type: 'circle', shape: { cx: arcX + (frame.azimuth >= 180 ? 1 : -1) * 29 * Math.cos(sunAngle),
      cy: arcY - 29 * Math.sin(sunAngle), r: 4 }, style: { fill: '#ffbf61' } },
    { type: 'text', left: 24, top: 15, style: { text: `${String(frame.hour).padStart(2, '0')}:00 IST`, fill: '#f4eee2', font: '600 24px sans-serif' } },
    { type: 'text', left: 24, top: 49, style: { text: `Sun az ${frame.azimuth.toFixed(0)}° · elev ${frame.elevation.toFixed(1)}°`, fill: '#ffbf61', font: '12px sans-serif' } },
    { type: 'group', left: (w - size) / 2, top: 75, children: [
      { type: 'image', style: { image, width: size, height: size } },
      { type: 'polyline', shape: { points: line }, style: { stroke: '#071525', lineWidth: 5 }, clipPath: { type: 'rect', shape: { x: 0, y: 0, width: size, height: size } } },
      { type: 'polyline', shape: { points: line }, style: { stroke: '#f4eee2', lineWidth: 2 }, clipPath: { type: 'rect', shape: { x: 0, y: 0, width: size, height: size } } }
    ] },
    { type: 'text', left: 24, bottom: 7, style: { text: `Street ${d.edge_id} · same tile · true 2 m mask`, fill: '#f4eee2', font: '11px sans-serif' } }
  ]
};
