const fields = context.panel.data.series[0]?.fields;
if (!fields?.length) throw new Error('Departure comparisons unavailable');
const width = context.panel.chart.getWidth();
const mobile = width < 650;
const names = ['Best remaining departure', 'Best departure · 08–17', 'Worst departure · 08–17'];
const values = names.map(name => {
  const field = fields.find(field => field.name === name);
  if (!field?.values.length) throw new Error(`Missing departure: ${name}`);
  return String(field.values[0]);
});
return {
  backgroundColor: '#071525',
  animation: false,
  aria: { enabled: true, label: { description: names.map((name, i) => `${name}: ${values[i]}`).join('. ') } },
  graphic: names.flatMap((name, i) => [
    { type: 'text', left: mobile ? 24 : 24 + i * width / 3, top: mobile ? 14 + i * 64 : 38,
      style: { text: name, fill: '#f4eee2', font: '14px sans-serif' } },
    { type: 'text', left: mobile ? 24 : 24 + i * width / 3, top: mobile ? 36 + i * 64 : 72,
      style: { text: values[i], fill: '#49d9df', font: `${mobile ? 18 : 26}px sans-serif` } }
  ])
};
