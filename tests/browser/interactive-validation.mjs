/**
 * Run against an already signed-in personal-stack Playwright page.
 * Never supply service tokens, extract cookies, or add global auth headers.
 */
import { join } from 'node:path';
import { expect } from '@playwright/test';

export async function validateControls(page, directory, replayOnly = false) {
  const replay = page.getByRole('region').nth(5);
  await replay.scrollIntoViewIfNeeded();
  const chart = replay.locator('[aria-label^="fastest replay,"]');
  await chart.waitFor({ timeout: 30000 });
  await expect(chart).toHaveAttribute('aria-label', /0% of walk/);
  const canvas = replay.locator('canvas').first();
  const box = await canvas.boundingBox();
  if (!box) throw new Error('Replay canvas unavailable');
  await canvas.click({ position: { x: 42, y: box.height - 35 } });
  await expect.poll(() => chart.getAttribute('aria-label'), { timeout: 10000 }).not.toMatch(/0% of walk/);
  await canvas.click({ position: { x: 42, y: box.height - 35 } });
  await page.waitForTimeout(400);
  const paused = await chart.getAttribute('aria-label');
  await page.waitForTimeout(800);
  await expect(chart).toHaveAttribute('aria-label', paused);
  const percent = Number(paused.match(/(\d+)% of walk/)[1]);
  await page.mouse.move(box.x + 102 + percent / 100 * (box.width - 168), box.y + box.height - 35);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width - 36, box.y + box.height - 35, { steps: 15 });
  await page.mouse.up();
  await expect(chart).toHaveAttribute('aria-label', /100% of walk/);
  const completed = await chart.getAttribute('aria-label');
  await replay.screenshot({ path: join(directory, 'replay-complete.png') });
  if (replayOnly) return { replayPaused: paused, replayCompleted: completed };

  await page.getByRole('region').first().scrollIntoViewIfNeeded();
  const map = page.getByRole('region').nth(1).locator('[aria-label^="Both walking routes:"]');
  const initialRoute = await map.getAttribute('aria-label');
  await page.getByRole('combobox', { name: 'End place', exact: true }).click();
  const option = page.getByRole('option').filter({ hasNotText: 'Natesan Park' }).first();
  await option.waitFor({ timeout: 10000 });
  const selected = await option.innerText();
  await option.click();
  await expect.poll(() => map.getAttribute('aria-label'), { timeout: 30000 }).not.toBe(initialRoute);

  const ranges = [];
  for (const [label, minimum] of [['Last 24 hours', 23], ['Last 2 days', 47], ['Last 2 hours', 1]]) {
    const responses = [];
    const structures = new Set();
    let cancelled = 0;
    const listener = response => {
      if (!new URL(response.url()).pathname.includes('query')) return;
      responses.push(response.json().then(data => {
        structures.add(Object.keys(data).join(','));
        const frames = Object.values(data.results ?? {}).flatMap(result => result.frames ?? []);
        const frame = frames.find(frame => frame.schema.fields.some(field => field.name === 'Temperature'));
        return frame?.data.values[0].length ?? 0;
      }).catch(error => {
        if (error.message.includes('Response body is not available for a response that was navigated away from')) {
          cancelled++;
          return 0; // Never accept a cancelled query as current weather evidence.
        }
        throw new Error('Unable to parse a Grafana query response; not a recognised range-change cancellation');
      }));
    };
    page.on('response', listener);
    try {
    await page.getByRole('button', { name: /Last (2 hours|24 hours|2 days)/ }).click();
    await page.getByText(label, { exact: true }).last().click();
    await page.getByRole('region').nth(18).scrollIntoViewIfNeeded();
    await expect.poll(async () => Math.max(0, ...(await Promise.all(responses)).filter(rows => rows >= minimum && rows <= minimum + 1)),
      { timeout: 30000, message: `${label} must return hourly weather` }).toBeGreaterThanOrEqual(minimum);
    const rows = Math.max(...(await Promise.all(responses)).filter(rows => rows >= minimum && rows <= minimum + 1));
    ranges.push({ range: label, weatherRows: rows });
    await Promise.all(responses);
    } finally {
      page.off('response', listener);
      if (cancelled) console.log(`${label}: ${cancelled} previous-range response bodies were cancelled; only returned hourly rows count`);
      if (!ranges.some(range => range.range === label)) console.log('Weather response keys:', [...structures].join(' / '));
    }
  }
  return { replayPaused: paused, replayCompleted: completed, selectedEnd: selected, ranges };
}

export async function validateInteractive(page, screenshotDirectory, width,
  url = 'https://gowthamb1711.grafana.net/d/shaderoute-interactive') {
  if (new URL(url).origin !== 'https://gowthamb1711.grafana.net') throw new Error('Personal stack only');
  const errors = [];
  const responses = [];
  const pendingQueries = new Set();
  const isQuery = request => {
    const url = new URL(request.url());
    return url.origin === 'https://gowthamb1711.grafana.net' && url.pathname.includes('query');
  };
  const started = request => { if (isQuery(request)) pendingQueries.add(request); };
  const finished = request => { pendingQueries.delete(request); };
  const failed = request => {
    if (isQuery(request)) errors.push(`Query request failed at ${new URL(request.url()).pathname}`);
    pendingQueries.delete(request);
  };
  const postPaths = new Set();
  const listener = response => {
    const url = new URL(response.url());
    if (response.request().method() === 'POST' && url.origin === 'https://gowthamb1711.grafana.net') {
      postPaths.add(url.pathname);
    }
    if (!url.pathname.includes('query')) return;
    const pending = response.body().then(body => {
      const data = JSON.parse(body.toString());
      for (const result of Object.values(data.results ?? {})) {
        if (result.error) errors.push(result.error);
      }
      return body.length;
    });
    responses.push(pending);
  };
  page.on('response', listener);
  page.on('request', started);
  page.on('requestfinished', finished);
  page.on('requestfailed', failed);
  try {
    await page.setViewportSize({ width, height: width < 600 ? 900 : 1080 });
    await page.goto(url);
    await page.getByRole('combobox', { name: 'Start place', exact: true }).waitFor({ timeout: 30000 });
    if (await page.evaluate(() => innerWidth) !== width) throw new Error('Browser did not retain the requested viewport');
    const menu = page.getByRole('button', { name: 'Close menu', exact: true });
    if (await menu.count()) await menu.click();
    const banner = page.getByRole('button', { name: 'Close alert', exact: true });
    if (await banner.count()) await banner.click();
    const regions = page.getByRole('region');
    if (await regions.count() !== 29) throw new Error('Expected all 29 dashboard panels');
    const evidence = [];
    for (let index = 0; index < 29; index++) {
      const region = regions.nth(index);
      await region.scrollIntoViewIfNeeded();
      await page.waitForTimeout(index === 14 ? 2500 : 650);
      await expect.poll(() => pendingQueries.size, { timeout: 30000 }).toBe(0);
      await Promise.all(responses);
      await page.waitForTimeout(200);
      await region.getByText('No data', { exact: true }).waitFor({ state: 'hidden', timeout: 30000 });
      const title = await region.getAttribute('aria-label');
      const text = await region.innerText();
      if (/\bNo data\b|ECharts Execution Error|Field not found|Data is missing|db query error/i.test(text)) {
        throw new Error(`Failed panel ${title}: ${text}`);
      }
      const rect = await region.boundingBox();
      if (!rect || rect.width < 250 || rect.width > width || rect.height < 100) throw new Error(`Cramped or overflowing panel: ${title}`);
      const iframe = region.locator('iframe');
      if (await iframe.count()) {
        const frame = await (await iframe.elementHandle()).contentFrame();
        if (!frame) throw new Error(`Iframe unavailable: ${title}`);
        if (await frame.locator('img').count()) {
          await frame.waitForFunction(() => [...document.images].every(image => image.complete && image.naturalWidth > 0),
            undefined, { timeout: 30000 });
        }
        const clipped = await frame.locator('h1,h2,p,a,small,img').evaluateAll(elements => elements.filter(element => {
          const rect = element.getBoundingClientRect();
          return rect.bottom > innerHeight + 2 || rect.right > innerWidth + 2 || rect.left < -2;
        }).map(element => element.tagName));
        if (clipped.length) throw new Error(`Clipped ${title}: ${clipped.join(',')}`);
        const images = await frame.locator('img').evaluateAll(elements =>
          elements.every(image => image.complete && image.naturalWidth > 0));
        if (!images) throw new Error(`Image failed: ${title}`);
      }
      // Omit only platform sticky chrome from panel exports, never panel content.
      const chrome = await region.evaluateHandle(region => [...document.querySelectorAll('body *')].filter(element =>
        ['fixed', 'sticky'].includes(getComputedStyle(element).position)
        && !region.contains(element) && !element.contains(region)
        && !element.closest('table,[role="table"],[role="grid"]'))
        .map(element => {
          const visibility = element.style.visibility;
          element.style.visibility = 'hidden';
          return { element, visibility };
        }));
      try {
        await region.screenshot({ path: join(screenshotDirectory, `${width}-panel-${index + 1}.png`) });
      } finally {
        await chrome.evaluate(elements => elements.forEach(({ element, visibility }) => { element.style.visibility = visibility; }));
        await chrome.dispose();
      }
      evidence.push({ panel: index + 1, title, width: Math.round(rect.width), height: Math.round(rect.height) });
    }
    const bytes = (await Promise.all(responses)).reduce((sum, size) => sum + size, 0);
    if (!bytes || !responses.length) throw new Error(`Query payload measurement unavailable; POST paths: ${[...postPaths].join(', ')}`);
    if (errors.length) throw new Error(errors.join('\n'));
    await regions.first().scrollIntoViewIfNeeded();
    await page.screenshot({ path: join(screenshotDirectory, `${width}-overview.png`) });
    return { width, panels: evidence, decodedQueryBytes: bytes, queryResponses: responses.length };
  } finally {
    page.off('response', listener);
    page.off('request', started);
    page.off('requestfinished', finished);
    page.off('requestfailed', failed);
  }
}
