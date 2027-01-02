import { chromium } from '@playwright/test';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';

import { validateInteractive, validateControls } from './interactive-validation.mjs';

const root = resolve('../..');
const settings = Object.fromEntries((await readFile(resolve(root, '.env'), 'utf8')).split('\n')
  .filter(line => line.includes('=') && !line.trimStart().startsWith('#'))
  .map(line => {
    const position = line.indexOf('=');
    return [line.slice(0, position), line.slice(position + 1).trim().replace(/^['"]|['"]$/g, '')];
  }));
const origin = 'https://gowthamb1711.grafana.net';
if (settings.GRAFANA_CLOUD_URL !== origin || !settings.GRAFANA_CLOUD_TOKEN) {
  throw new Error('Only the existing personal-stack credentials may be used');
}
const daylight = process.argv.includes('--daylight');
const directory = resolve(root, 'docs/screenshots/interactive', daylight ? 'daylight' : '.');
const url = new URL(origin + '/d/shaderoute-interactive');
if (daylight) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit'
  }).formatToParts(new Date()).map(part => [part.type, part.value]));
  const to = new Date(`${parts.year}-${parts.month}-${parts.day}T12:00:00+05:30`).getTime();
  url.searchParams.set('from', String(to - 7200000));
  url.searchParams.set('to', String(to));
}
await mkdir(directory, { recursive: true });
const browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
const results = [];
const controlsOnly = process.argv.includes('--controls-only');
try {
  for (const width of controlsOnly ? [1920] : [1920, 1366, 390]) {
    const context = await browser.newContext({ viewport: { width, height: width < 600 ? 900 : 1080 } });
    try {
      // No global auth headers: credentials stay in Node and only reach the personal origin.
      // Do not follow redirects with the credential; the next browser request is checked again.
      await context.route('**/*', async route => {
        const headers = { ...route.request().headers() };
        delete headers.authorization;
        if (new URL(route.request().url()).origin !== origin) {
          await route.continue({ headers });
          return;
        }
        let response;
        try {
          response = await route.fetch({
            headers: { ...headers, authorization: `Bearer ${settings.GRAFANA_CLOUD_TOKEN}` },
            maxRedirects: 0
          });
        } catch {
          throw new Error(`Personal Grafana transport failed at ${new URL(route.request().url()).pathname}; credential-bearing details omitted`);
        }
        await route.fulfill({ response });
      });
      const page = await context.newPage();
      if (controlsOnly) {
        await page.goto(origin + '/d/shaderoute-interactive');
        await page.getByRole('combobox', { name: 'Start place', exact: true }).waitFor({ timeout: 30000 });
        const menu = page.getByRole('button', { name: 'Close menu', exact: true });
        if (await menu.count()) await menu.click();
        console.log(JSON.stringify(await validateControls(page, directory)));
        continue;
      }
      const result = await validateInteractive(page, directory, width, url.href);
      results.push(result);
      console.log(`PASS ${width}px: ${result.panels.length} panels, ${result.queryResponses} query responses, ${result.decodedQueryBytes} decoded query bytes`);
      if (width === 1920) {
        result.controls = await validateControls(page, directory, daylight);
        console.log(daylight ? 'PASS daylight replay play/pause/scrub' : 'PASS replay play/pause/scrub, route dropdown and all three time ranges');
      }
    } finally {
      await context.unrouteAll({ behavior: 'wait' });
      await context.close();
    }
  }
  if (!controlsOnly) {
    const anonymous = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    try {
      const page = await anonymous.newPage();
      await page.goto(origin + '/public-dashboards/b4bd3b0a4ff841cea7dc2ce2a9e0bf8a');
      await page.getByRole('region').first().waitFor({ timeout: 30000 });
      if (await page.getByRole('region').count() !== 35) throw new Error('Public backup missing panels');
      for (const region of await page.getByRole('region').all()) {
        await region.scrollIntoViewIfNeeded();
        await page.waitForTimeout(300);
        if (/\bNo data\b|Data is missing|db query error/i.test(await region.innerText())) throw new Error('Public backup panel failed');
      }
      console.log('PASS anonymous public backup: all 35 panels');
    } finally {
      await anonymous.close();
    }
    await writeFile(resolve(directory, 'validation.json'), JSON.stringify(results, null, 2) + '\n');
  }
} finally {
  await browser.close();
}
