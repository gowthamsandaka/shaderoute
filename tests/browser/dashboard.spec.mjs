import { test, expect } from '@playwright/test';
import { mkdir, writeFile } from 'node:fs/promises';

const base = process.env.GRAFANA_TEST_URL ?? 'http://localhost:3300';
const screenshots = new URL('../../docs/screenshots/', import.meta.url).pathname;
const publicSectionScreenshots = new URL('../../docs/screenshots/public-sections/', import.meta.url).pathname;

async function loadAllPanels(page, panelCount) {
  const panels = page.locator('.react-grid-item');
  await expect(panels).toHaveCount(panelCount);
  for (const panel of await panels.all()) {
    await panel.scrollIntoViewIfNeeded();
    await expect(panel.getByRole('region')).toBeVisible();
  }
  await expect(page.getByRole('region')).toHaveCount(panelCount);
}

async function checkPanels(page, uid, mobile = false) {
  for (const region of await page.getByRole('region').all()) {
    await region.scrollIntoViewIfNeeded();
    const heading = await region.getByRole('heading').first().innerText();
    await expect.poll(async () => {
      if (await region.locator('iframe').count()) {
        return (await region.locator('iframe').contentFrame().locator('body').innerText()).trim().length > 0;
      }
      return (await region.innerText()).replace(heading, '').trim().length > 0
        || await region.locator('canvas,table,.ol-viewport').count() > 0;
    },
    { timeout: 10000, message: `Panel must render data: ${heading}` }).toBeTruthy();
    await expect(region.getByText('No data', { exact: true })).toHaveCount(0);
    await expect(region.getByText('Data is missing a time field', { exact: true })).toHaveCount(0);
    if (uid === 'shaderoute-cloud-public') {
      const headingSlug = heading.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
      await mkdir(publicSectionScreenshots, { recursive: true });
      await region.screenshot({
        path: `${publicSectionScreenshots}shaderoute-public-${mobile ? 'phone' : 'desktop'}-${headingSlug}.png`,
      });
    }
    const prefix = `${screenshots}/${uid}-${mobile ? 'mobile-' : ''}`;
    if (uid === 'shaderoute-cloud-public') {
      if (heading.startsWith('If I must leave')) {
        await expect(region.getByText('No detour needed', { exact: true })).toBeVisible();
      } else if (heading.startsWith('When should I leave?')) {
        await expect(region.getByText('17:00', { exact: true }).first()).toBeVisible();
      } else if (heading.startsWith('Coverage')) {
        await expect(region.getByText('Buildings using estimated height', { exact: true })).toBeVisible();
      }
      const tables = [
        'If I must leave', 'When should I leave?', 'Every route',
        'Shade clusters', 'Plant here', 'Replay sources', 'Coverage',
      ];
      const index = tables.findIndex(title => heading.startsWith(title));
      if (index >= 0) {
        await expect(region.locator('td,[role="cell"],[role="gridcell"]')).not.toHaveCount(0);
        await region.screenshot({ path: `${prefix}table-${index}.png` });
      }
      if (heading.startsWith('Shade routes cut')) {
        await expect(region).toContainText(/\d+(?:\.\d+)?%/);
        await region.screenshot({ path: `${prefix}headline.png` });
      } else if (heading === 'Your walk, less sun') {
        await region.screenshot({ path: `${prefix}question.png` });
      }
    }
    if (await region.locator('.ol-viewport').count() > 0) {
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

test('Cloud public replay displays every panel without an authenticated session', async ({ page }) => {
  test.skip(!process.env.GRAFANA_PUBLIC_URL, 'Set GRAFANA_PUBLIC_URL to the personal Cloud public share');
  test.setTimeout(180000);
  const url = new URL(process.env.GRAFANA_PUBLIC_URL);
  expect(url.origin).toBe('https://gowthamb1711.grafana.net');
  expect(url.pathname).toMatch(/^\/public-dashboards\/[a-z0-9]+$/);
  expect(await page.context().cookies(url.origin)).toEqual([]);
  const metadata = await page.request.get(
    `${url.origin}/api/public/dashboards/${url.pathname.split('/').at(-1)}`);
  expect(metadata.status()).toBe(200);
  const { dashboard } = await metadata.json();
  expect(dashboard.uid).toBe('shaderoute-public');
  expect(dashboard.refresh).toBe('');
  const requiredPanels = [
    [20, 'main map', 'geomap'],
    [4, 'direct-sun reduction headline', 'stat'],
    [11, 'hero chart', 'barchart'],
    [2, 'departure recommendation', 'table'],
    [3, 'noon route recommendation', 'table'],
    [25, 'Should I walk now', 'stat'],
    [30, 'shade evidence', 'piechart'],
    [31, 'walk replay', 'timeseries'],
    [32, 'shade clusters', 'table'],
    [33, 'plant here', 'table'],
    [34, 'shadow clock', 'barchart'],
    [38, 'satellite view', 'geomap'],
  ];
  for (const [id, name, type] of requiredPanels) {
    expect(dashboard.panels.find(panel => panel.id === id)?.type, name).toBe(type);
  }
  for (let i = 0; i < dashboard.panels.length; i++) {
    const first = dashboard.panels[i].gridPos;
    for (const panel of dashboard.panels.slice(i + 1)) {
      const second = panel.gridPos;
      const overlaps = first.x < second.x + second.w && first.x + first.w > second.x
        && first.y < second.y + second.h && first.y + first.h > second.y;
      expect(overlaps, `panels ${dashboard.panels[i].id} and ${panel.id} must not overlap`).toBeFalsy();
    }
  }
  const queries = [];
  const payloads = [];
  const basemapTiles = [];
  const satelliteTiles = [];
  let device = 'desktop';
  const network = await page.context().newCDPSession(page);
  const requests = new Map();
  const transfers = [];
  const aborted = [];
  await network.send('Network.enable');
  network.on('Network.responseReceived', event => requests.set(event.requestId, device));
  network.on('Network.loadingFinished', event => transfers.push({
    device: requests.get(event.requestId) ?? device,
    bytes: event.encodedDataLength,
  }));
  network.on('Network.loadingFailed', event => aborted.push(event.errorText));
  page.on('response', response => {
    const resource = new URL(response.url());
    if (resource.hostname.endsWith('cartocdn.com') && /\/\d+\/\d+\/\d+\.(png|mvt|pbf)$/.test(resource.pathname)) {
      basemapTiles.push(response.status());
    }
    if (resource.hostname.endsWith('arcgisonline.com')
      && resource.pathname.includes('/World_Imagery/MapServer/tile/')) {
      satelliteTiles.push(response.status());
    }
    if (/\/api\/public\/dashboards\/.*\/query$/.test(new URL(response.url()).pathname)) {
      const load = device;
      queries.push((async () => {
        const headers = await response.request().allHeaders();
        expect(headers.authorization).toBeUndefined();
        expect(response.status()).toBe(200);
        const body = await response.body();
        const results = Object.values(JSON.parse(body.toString()).results);
        expect(results.length).toBeGreaterThan(0);
        for (const result of results) {
          expect(result.error).toBeFalsy();
          expect(result.frames.some(frame => frame.data.values.some(column => column.length > 0))).toBeTruthy();
        }
        const panelId = Number(new URL(response.url()).pathname.split('/').at(-2));
        if (panelId === 31) {
          expect(results.some(result => result.frames.some(
            frame => frame.schema?.fields?.some(field => field.type === 'time')))).toBeTruthy();
        }
        if (panelId === 30) {
          const fieldNames = results.flatMap(result => result.frames)
            .flatMap(frame => frame.schema?.fields?.map(field => field.name) ?? []);
          expect(fieldNames).toEqual(expect.arrayContaining(['Shade', 'Direct sun']));
        }
        if (panelId === 32 || panelId === 33) {
          const lengthField = panelId === 32 ? 'Cluster length m' : 'Unshaded length m';
          for (const frame of results.flatMap(result => result.frames)) {
            const fields = frame.schema?.fields ?? [];
            const startIndex = fields.findIndex(field => field.name === 'Start sample');
            const endIndex = fields.findIndex(field => field.name === 'End sample');
            const lengthIndex = fields.findIndex(field => field.name === lengthField);
            expect([startIndex, endIndex, lengthIndex].every(index => index >= 0)).toBeTruthy();
            const values = frame.data.values;
            for (let row = 0; row < values[startIndex].length; row++) {
              const start = Number(values[startIndex][row]);
              const end = Number(values[endIndex][row]);
              const length = Number(values[lengthIndex][row]);
              expect(end).toBeGreaterThanOrEqual(start);
              expect(length).toBeGreaterThan(0);
              expect(length).toBeLessThanOrEqual((end - start) * 10 + 1);
            }
          }
        }
        const sizes = await response.request().sizes();
        payloads.push({
          device: load,
          panel: panelId,
          decodedBytes: body.length,
          transferredBytes: sizes.responseBodySize,
          rows: results.reduce((sum, result) => sum + result.frames.reduce(
            (count, frame) => count + (frame.data.values[0]?.length ?? 0), 0), 0),
        });
      })());
    }
  });
  await page.setViewportSize({ width: 1280, height: 1000 });
  await page.goto(url.href, { waitUntil: 'networkidle' });
  await expect(page.getByText('Summer replay', { exact: false }).first()).toBeVisible();
  await mkdir(screenshots, { recursive: true });
  for (const mobile of [false, true]) {
    if (mobile) {
      device = 'mobile';
      await page.setViewportSize({ width: 390, height: 844 });
      await page.reload({ waitUntil: 'networkidle' });
    }
    await loadAllPanels(page, 29);
    await expect.poll(
      () => payloads.filter(item => item.device === device).length,
      { timeout: 30000, message: `${device} must complete all panel queries before screenshots` },
    ).toBe(23);
    await Promise.all(queries);
    await expect.poll(() => basemapTiles.length, { timeout: 30000 }).toBeGreaterThan(0);
    await expect.poll(() => satelliteTiles.length, { timeout: 30000 }).toBeGreaterThan(0);
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const questionPanel = page.getByRole('region').filter({
      has: page.getByRole('heading', { name: 'Your walk, less sun', exact: true }),
    });
    await questionPanel.scrollIntoViewIfNeeded();
    const questionBody = await questionPanel.locator('iframe').count()
      ? questionPanel.locator('iframe').contentFrame() : questionPanel;
    const question = questionBody.getByText(
      'Which street keeps you out of the sun — and when should you leave?', { exact: true });
    await expect(question).toBeVisible();
    const storyOrder = [1, 5, 25, 30, 20, 4, 31, 32, 33, 34, 2, 3, 11, 12, 13, 14, 35, 36, 38, 37, 24, 22, 23, 21, 39]
      .map(id => dashboard.panels.find(panel => panel.id === id).gridPos.y);
    expect(storyOrder.every((y, index) => index === 0 || y >= storyOrder[index - 1])).toBeTruthy();
    if (!mobile) {
      for (const id of [2, 3, 21, 22, 23]) {
        const panel = dashboard.panels.find(panel => panel.id === id);
        const region = page.getByRole('region').filter({
          has: page.getByRole('heading', { name: panel.title, exact: true }),
        });
        const overflow = await region.evaluate(element => [...element.querySelectorAll('*')]
          .filter(child => ['auto', 'scroll'].includes(getComputedStyle(child).overflowX))
          .map(child => child.scrollWidth - child.clientWidth));
        expect(overflow.every(width => width <= 1)).toBeTruthy();
      }
    }
    await checkPanels(page, 'shaderoute-cloud-public', mobile);
    await page.screenshot({
      path: `${screenshots}/shaderoute-cloud-public-${mobile ? 'mobile' : 'desktop'}.png`,
    });
  }
  expect(queries.length).toBe(46);
  expect(basemapTiles.length).toBeGreaterThan(0);
  expect(basemapTiles.every(status => status === 200)).toBeTruthy();
  expect(satelliteTiles.length).toBeGreaterThan(0);
  expect(satelliteTiles.every(status => status === 200)).toBeTruthy();
  await Promise.all(queries);
  for (const device of ['desktop', 'mobile']) {
    const critical = requiredPanels.map(([id, name]) => {
      const panel = payloads.find(item => item.device === device && item.panel === id);
      expect(panel, `${device}: ${name} must return public data`).toBeDefined();
      expect(panel.rows, `${device}: ${name}`).toBeGreaterThan(0);
      if (id === 20) expect(panel.rows).toBe(2943);
      return { panel: id, name, rows: panel.rows };
    });
    console.log('PUBLIC_CRITICAL', JSON.stringify({ device, panels: critical }));
  }
  const report = {
    measuredAt: new Date().toISOString(),
    unit: 'bytes; query JSON separately; full HTTP transfer includes headers/assets/map tiles',
    abortedRequests: aborted,
    loads: ['desktop', 'mobile'].map(device => {
      const panels = payloads.filter(item => item.device === device);
      return {
        device,
        queries: panels.length,
        decodedBytes: panels.reduce((sum, item) => sum + item.decodedBytes, 0),
        transferredBytes: panels.reduce((sum, item) => sum + item.transferredBytes, 0),
        fullHttpBytes: transfers.filter(item => item.device === device).reduce(
          (sum, item) => sum + item.bytes, 0),
        panels,
      };
    }),
  };
  await writeFile(`${screenshots}/shaderoute-cloud-public-payload.json`, JSON.stringify(report, null, 2) + '\n');
  console.log('PUBLIC_PAYLOAD', JSON.stringify(report.loads.map(({ panels, ...load }) => load)));
  await network.detach();
  const privateDashboard = await page.request.get(`${url.origin}/api/dashboards/uid/shaderoute-main`);
  expect([401, 403]).toContain(privateDashboard.status());
});

test('Cloud public Same Walk story renders and measures desktop and phone loads', async ({ page }) => {
  test.skip(!process.env.GRAFANA_SAME_WALK_PUBLIC_URL, 'Set GRAFANA_SAME_WALK_PUBLIC_URL to the new personal Cloud share');
  test.setTimeout(180000);
  const url = new URL(process.env.GRAFANA_SAME_WALK_PUBLIC_URL);
  expect(url.origin).toBe('https://gowthamb1711.grafana.net');
  expect(url.pathname).toMatch(/^\/public-dashboards\/[a-z0-9]+$/);
  expect(await page.context().cookies(url.origin)).toEqual([]);
  const accessToken = url.pathname.split('/').at(-1);
  const metadata = await page.request.get(`${url.origin}/api/public/dashboards/${accessToken}`);
  expect(metadata.status()).toBe(200);
  const { dashboard } = await metadata.json();
  expect(dashboard.uid).toBe('shaderoute-same-walk');
  expect(dashboard.refresh).toBe('');
  expect(dashboard.templating?.list ?? []).toEqual([]);
  expect(dashboard.panels).toHaveLength(35);
  const dataPanels = dashboard.panels.filter(panel => panel.targets?.length);
  const chapters = [
    '01 / THE CHOICE',
    '02 / WALK REPLAY',
    '03 / SHADOW CLOCK',
    '04 / THE STREET',
    '05 / HOW WE KNOW',
  ];
  for (const chapter of chapters) {
    expect(dashboard.panels.some(panel => panel.title === chapter), chapter).toBeTruthy();
  }

  const failures = [];
  const queryLoads = [];
  const imageStatuses = [];
  const osmTiles = [];
  const satelliteTiles = [];
  const transfers = [];
  let device = 'desktop';
  const network = await page.context().newCDPSession(page);
  const requestDevices = new Map();
  await network.send('Network.enable');
  network.on('Network.responseReceived', event => requestDevices.set(event.requestId, device));
  network.on('Network.loadingFinished', event => transfers.push({
    device: requestDevices.get(event.requestId) ?? device,
    bytes: event.encodedDataLength,
  }));
  page.on('response', response => {
    const resource = new URL(response.url());
    if (resource.hostname.endsWith('tile.openstreetmap.org')) osmTiles.push(response.status());
    if (resource.hostname.endsWith('arcgisonline.com')
      && resource.pathname.includes('/World_Imagery/MapServer/tile/')) satelliteTiles.push(response.status());
    if (resource.hostname === 'raw.githubusercontent.com'
      && resource.pathname.includes('/docs/images/')) imageStatuses.push(response.status());
    const queryPrefix = `/api/public/dashboards/${accessToken}/panels/`;
    if (!resource.pathname.startsWith(queryPrefix) || !resource.pathname.endsWith('/query')) return;
    const loadDevice = device;
    const panelId = Number(resource.pathname.split('/').at(-2));
    queryLoads.push((async () => {
      expect(response.status()).toBe(200);
      const body = await response.body();
      const results = Object.values(JSON.parse(body.toString()).results ?? {});
      expect(results.length).toBeGreaterThan(0);
      for (const result of results) {
        if (result.error) failures.push(result.error);
        expect(result.error).toBeFalsy();
        expect(result.frames?.some(frame => frame.data?.values?.some(column => column.length > 0))).toBeTruthy();
        if (panelId === 34) {
          const frame = result.frames[0];
          const fields = frame.schema.fields.map(field => field.name);
          const journeys = frame.data.values[fields.indexOf('Journey')];
          expect(journeys).toHaveLength(4);
          expect(new Set(journeys).size).toBe(4);
          const departures = frame.data.values[fields.indexOf('Departure')];
          const decisions = frame.data.values[fields.indexOf('Detour decision')];
          const saved = frame.data.values[fields.indexOf('Sun saved min')];
          departures.forEach((departure, index) => {
            if (departure.startsWith('Unavailable')) {
              expect(decisions[index]).toBe('Not evaluated');
              expect(saved[index]).toBeNull();
            } else {
              expect(departure).toMatch(/^(0[89]|1[0-7]):00 IST$/);
              expect(typeof saved[index]).toBe('number');
            }
          });
        }
      }
      const sizes = await response.request().sizes();
      return {
        device: loadDevice,
        panel: panelId,
        decodedBytes: body.length,
        transferredBytes: sizes.responseBodySize,
        rows: results.reduce((sum, result) => sum + result.frames.reduce(
          (count, frame) => count + (frame.data.values[0]?.length ?? 0), 0), 0),
      };
    })());
  });

  await mkdir(screenshots, { recursive: true });
  for (const mobile of [false, true]) {
    device = mobile ? 'mobile' : 'desktop';
    await page.setViewportSize(mobile ? { width: 390, height: 844 } : { width: 1280, height: 1000 });
    await page.goto(url.href, { waitUntil: 'networkidle' });
    const closeMenu = page.getByRole('button', { name: 'Close menu', exact: true });
    if (await closeMenu.isVisible()) await closeMenu.click();
    await expect(page.getByText('ShadeRoute — Same walk. Different sun.', { exact: false }).first()).toBeVisible();
    await loadAllPanels(page, dashboard.panels.length);
    for (const region of await page.getByRole('region').all()) {
      await region.scrollIntoViewIfNeeded();
      const heading = await region.getByRole('heading').first().innerText();
      await expect(region.getByText('No data', { exact: true }), heading).toHaveCount(0);
      await expect(region.getByText('Data is missing a time field', { exact: true }), heading).toHaveCount(0);
    }
    await expect.poll(
      () => queryLoads.length,
      { timeout: 30000, message: `${device} public panels must complete their queries` },
    ).toBe((mobile ? dataPanels.length * 2 : dataPanels.length));
    await Promise.all(queryLoads);
    for (const title of [
      '01 / THE CHOICE', 'Two clocks · forecast now / summer replay',
      'Source · OpenStreetMap', 'Source · Meta / WRI canopy', 'Source · Open-Meteo archive',
    ]) {
      const region = page.getByRole('region').filter({
        has: page.getByRole('heading', { name: title, exact: true }),
      });
      await region.scrollIntoViewIfNeeded();
      const iframe = region.locator('iframe');
      const key = region.frameLocator('iframe').locator(
        title === '01 / THE CHOICE' ? 'h1' : title.startsWith('Source') ? 'a' : 'summary',
      );
      await expect(key).toBeVisible();
      const bounds = await iframe.boundingBox();
      const content = await key.boundingBox();
      expect(content.y).toBeGreaterThanOrEqual(bounds.y);
      expect(content.y + content.height).toBeLessThanOrEqual(bounds.y + bounds.height);
    }
    await page.setViewportSize(mobile ? { width: 390, height: 2700 } : { width: 1280, height: 1600 });
    for (const chapter of chapters) {
      const heading = page.getByRole('heading', { name: chapter, exact: true });
      await expect(heading).toBeVisible();
      await heading.evaluate(element => window.scrollTo(0, window.scrollY + element.getBoundingClientRect().top - 56));
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      await page.screenshot({
        path: `${screenshots}/shaderoute-same-walk-${mobile ? 'phone' : 'desktop'}-${chapter.slice(0, 2)}.png`,
      });
      if (mobile && chapter === '05 / HOW WE KNOW') {
        const footer = page.getByRole('region').filter({
          has: page.getByRole('heading', { name: 'Assumptions, uncertainty and footer', exact: true }),
        }).frameLocator('iframe').getByText('Modeled sun exposure · not safety advice', { exact: true });
        await footer.scrollIntoViewIfNeeded();
        await expect(footer).toBeVisible();
        const box = await footer.boundingBox();
        expect(box).not.toBeNull();
        expect(box.y).toBeGreaterThanOrEqual(0);
        expect(box.y + box.height).toBeLessThanOrEqual(2700);
        await page.screenshot({ path: `${screenshots}/shaderoute-same-walk-phone-05-footer.png` });
      }
    }
  }
  const queryPayloads = await Promise.all(queryLoads);
  expect(queryPayloads.filter(item => item.device === 'desktop')).toHaveLength(dataPanels.length);
  expect(queryPayloads.filter(item => item.device === 'mobile')).toHaveLength(dataPanels.length);
  expect(failures).toEqual([]);
  expect(imageStatuses.length).toBeGreaterThan(0);
  expect(imageStatuses.every(status => status === 200)).toBeTruthy();
  expect(osmTiles.length).toBeGreaterThan(0);
  expect(osmTiles.every(status => status === 200)).toBeTruthy();
  expect(satelliteTiles.length).toBeGreaterThan(0);
  expect(satelliteTiles.every(status => status === 200)).toBeTruthy();
  const payloadReport = {
    measuredAt: new Date().toISOString(),
    unit: 'bytes; query responses exclude dashboards assets, map tiles, and HTTP headers',
    loads: ['desktop', 'mobile'].map(loadDevice => {
      const panels = queryPayloads.filter(item => item.device === loadDevice);
      return {
        device: loadDevice,
        queries: panels.length,
        decodedQueryBytes: panels.reduce((sum, item) => sum + item.decodedBytes, 0),
        transferredQueryBodyBytes: panels.reduce((sum, item) => sum + item.transferredBytes, 0),
        fullHttpBytes: transfers.filter(item => item.device === loadDevice).reduce(
          (sum, item) => sum + item.bytes, 0),
        returnedRows: panels.reduce((sum, item) => sum + item.rows, 0),
      };
    }),
    mapTileResponses: { osm: osmTiles.length, satellite: satelliteTiles.length },
    imageResponses: imageStatuses.length,
  };
  await writeFile(
    `${screenshots}/shaderoute-same-walk-payload.json`,
    JSON.stringify(payloadReport, null, 2) + '\n',
  );
  console.log('SAME_WALK_PUBLIC_PAYLOAD', JSON.stringify(payloadReport));
  await network.detach();
});
