const frames = context.panel.data.series;
if (!frames.length) throw new Error('Departure-hour model unavailable');
const frame = frames[0];
const read = name => {
  const f = frame.fields.find(f => f.name === name);
  if (!f) throw new Error(`Missing departure field: ${name}`);
  return f.values;
};
const hours = read('hour'), variants = read('variant'), sun = read('sun_minutes');
const series = ['fastest', 'shade'].map(variant => ({
  name: variant === 'shade' ? 'More shade' : 'Fastest', type: 'line',
  data: Array.from(hours, (h, i) => variants[i] === variant ? [h, sun[i]] : null).filter(Boolean),
  lineStyle: { color: variant === 'shade' ? '#49d9df' : '#ffbf61', width: 3 },
  itemStyle: { color: variant === 'shade' ? '#49d9df' : '#ffbf61' }, symbolSize: 7,
  markLine: variant === 'shade' ? { symbol: 'none', lineStyle: { color: '#f4eee2', type: 'dashed' },
    data: [{ xAxis: 12, label: { formatter: 'Noon', color: '#f4eee2' } }] } : undefined
}));
if (series.some(s => s.data.length !== 13)) throw new Error('Departure chart needs all 06:00–18:00 hours');
return {
  backgroundColor: '#071525', aria: { enabled: true, description: 'Two modelled direct-sun series, fastest and more shade, from 06:00 through 18:00. Noon is marked.' },
  legend: { bottom: 8, textStyle: { color: '#f4eee2' } },
  tooltip: { trigger: 'axis' }, grid: { left: 55, right: 28, top: 35, bottom: 65 },
  xAxis: { type: 'value', min: 6, max: 18, interval: 2,
    axisLabel: { color: '#f4eee2', formatter: h => `${String(h).padStart(2, '0')}:00` },
    splitLine: { show: false } },
  yAxis: { type: 'value', name: 'Sun min', nameTextStyle: { color: '#f4eee2' },
    axisLabel: { color: '#f4eee2' }, splitLine: { lineStyle: { color: '#19334c' } } }, series
};
