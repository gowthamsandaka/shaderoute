import { test, expect } from '@playwright/test';
import { mkdir } from 'node:fs/promises';

const base = process.env.GRAFANA_TEST_URL ?? 'http://localhost:3300';
const screenshots = new URL('../../docs/screenshots/', import.meta.url).pathname;

async function loadAllPanels(page, panelCount) {
  const scroller = await page.evaluateHandle(() => {
    let element = document.querySelector('[role="region"],section[aria-label],section[aria-labelledby]');
    while (element) {
      if (element === document.body || element === document.documentElement) return document.scrollingElement;
      if (element.clientHeight > 0 && element.scrollHeight > element.clientHeight
          && ['auto', 'scroll'].includes(getComputedStyle(element).overflowY)) return element;
      element = element.parentElement;
    }
    return document.scrollingElement;
  });
  for (let top = 0; top <= await scroller.evaluate(element => element.scrollHeight) + 600; top += 600) {
    await scroller.evaluate((element, position) => { element.scrollTop = position; }, top);
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    await page.waitForLoadState('networkidle');
  }
  await expect(page.getByRole('region')).toHaveCount(panelCount);
}

async function checkPanels(page, uid, mobile = false) {
  for (const region of await page.getByRole('region').all()) {
    await region.scrollIntoViewIfNeeded();
    const heading = await region.getByRole('heading').first().innerText();
    await expect.poll(async () => (await region.innerText()).replace(heading, '').trim().length > 0
      || await region.locator('canvas,table,.ol-viewport').count() > 0,
    { timeout: 10000 }).toBeTruthy();
    await expect(region.getByText('No data', { exact: true })).toHaveCount(0);
    const prefix = `${screenshots}/${uid}-${mobile ? 'mobile-' : ''}`;
    if (heading.includes('map') || heading.includes('blue shade')) {
      await expect(region.locator('.ol-viewport')).toBeVisible();
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      await region.screenshot({ path: `${prefix}map.png` });
    } else if (await region.locator('canvas').count() > 0) {
      await region.screenshot({ path: `${prefix}chart.png` });
    }
  }
  await page.getByRole('region').first().scrollIntoViewIfNeeded();
  await expect(page.getByText('No data', { exact: true })).toHaveCount(0);
}

for (const [uid, name, suffix] of [
  ['shaderoute-main', 'How hot is my walk?', '?var-scenario=summer_replay&var-trip=teynampet_to_natesan&var-departure_hour=12'],
  ['shaderoute-health', 'Data & pipeline health', ''],
  ['shaderoute-public', 'Summer replay', ''],
]) {
  test(`${uid} displays populated panels without login`, async ({ page }) => {
    test.setTimeout(60000);
    const failures = [];
    const queries = [];
    page.on('response', async response => {
      if (response.url().includes('/api/ds/query')) {
        const result = await response.json();
        for (const value of Object.values(result.results ?? {})) {
          if (value.error) failures.push(value.error);
        }
        queries.push(response.status());
      }
    });
    const started = Date.now();
    await page.goto(`${base}/d/${uid}${suffix}`, { waitUntil: 'networkidle' });
    const closeMenu = page.getByRole('button', { name: 'Close menu', exact: true });
    if (await closeMenu.isVisible()) await closeMenu.click();
    await expect(page.getByText(name, { exact: false }).first()).toBeVisible({ timeout: 30000 });
    await expect.poll(() => queries.length, { timeout: 20000 }).toBeGreaterThan(0);
    await expect(page.getByRole('region').first()).toBeVisible();
    if (uid === 'shaderoute-main') {
      await expect(page.getByText('Shade-preferring', { exact: true }).first()).toBeVisible();
      expect(Date.now() - started).toBeLessThan(10000);
    }
    const dashboard = await page.request.get(`${base}/api/dashboards/uid/${uid}`);
    expect(dashboard.ok()).toBeTruthy();
    const panelCount = (await dashboard.json()).dashboard.panels.length;
    await loadAllPanels(page, panelCount);
    await mkdir(screenshots, { recursive: true });
    await checkPanels(page, uid);
    await page.screenshot({ path: `${screenshots}/${uid}-desktop.png`, fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.reload({ waitUntil: 'networkidle' });
    await expect(page.getByRole('region').first()).toBeVisible();
    await loadAllPanels(page, panelCount);
    await checkPanels(page, uid, true);
    await page.screenshot({ path: `${screenshots}/${uid}-mobile.png` });
    expect(queries.every(code => code === 200)).toBeTruthy();
    expect(failures).toEqual([]);
  });
}

test('anonymous viewer cannot create dashboards', async ({ request }) => {
  const before = await request.get(`${base}/api/search?query=shaderoute-permission-probe`);
  expect(await before.json()).toEqual([]);
  const denied = await request.post(`${base}/api/dashboards/db`, {
    data: { dashboard: { uid: 'shaderoute-permission-probe', title: 'shaderoute-permission-probe', panels: [] } },
  });
  expect([401, 403]).toContain(denied.status());
  const after = await request.get(`${base}/api/search?query=shaderoute-permission-probe`);
  expect(await after.json()).toEqual([]);
});
