// SPDX-License-Identifier: Apache-2.0
// Run with Node and playwright-core. Set CHROMIUM for a local browser and
// optionally SHOTS for unmodified first-viewport PNGs before any interaction.
'use strict';

const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright-core');

async function fits(page) {
  const extra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  assert.ok(extra <= 0, `Horizontal overflow of ${extra}px`);
}

// Do not focus controls programmatically. Every action must be reachable by Tab.
async function tabTo(page, control) {
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press('Tab');
    if (await control.evaluate(el => el === document.activeElement)) return;
  }
  assert.fail(`Keyboard cannot reach ${control}`);
}

async function activate(page, name) {
  await tabTo(page, page.getByRole('button', {name}));
  await page.keyboard.press('Enter');
}

async function posters(page) {
  const radio = name => page.getByRole('radio', {name, exact: true});
  const sample = page.getByRole('img', {name: /low tide/i});
  async function quote(copies, inks, price) {
    await page.getByText('£' + price, {exact: true}).waitFor();
    assert.ok(await radio(String(copies)).isChecked());
    assert.ok(await radio(inks === 1 ? /one ink/i : /two inks/i).isChecked());
    await fits(page);
  }

  await quote(50, 1, '48.00');
  await tabTo(page, radio('50'));
  await page.keyboard.press('ArrowRight');
  await quote(100, 1, '78.00');
  await page.keyboard.press('ArrowRight');
  await quote(200, 1, '138.00');
  await tabTo(page, radio(/one ink/i));
  const navy = await sample.screenshot({animations: 'disabled'});
  await page.keyboard.press('ArrowRight');
  await quote(200, 2, '206.00');
  const two = await sample.screenshot({animations: 'disabled'});
  assert.ok(!navy.equals(two), 'The second ink did not change the rendered sample');

  await tabTo(page, radio('200'));
  await page.keyboard.press('ArrowLeft');
  await quote(100, 2, '121.00');
  await page.keyboard.press('ArrowLeft');
  await quote(50, 2, '78.50');
  await page.keyboard.press('ArrowRight');
  await quote(100, 2, '121.00');
  await activate(page, /reset/i);
  await quote(50, 1, '48.00');
}

async function editions(page) {
  const low = await page.getByRole('img', {name: /six bare pier posts/i}).boundingBox();
  const high = await page.getByRole('img', {name: /single wave/i}).boundingBox();
  assert.ok(low && high && low.width > 0 && high.width > 0);
  // One scale in both axes for the 60 × 30 and 30 × 45 cm sheets.
  assert.ok(Math.abs(low.width - 2 * high.width) < 2);
  assert.ok(Math.abs(low.height - high.width) < 2);
  assert.ok(Math.abs(high.height - 1.5 * high.width) < 2);

  const dialog = page.getByRole('dialog');
  async function inspect(name, other) {
    await activate(page, /^shortlist\s*1$/i);
    const contents = await dialog.innerText();
    assert.match(contents, name);
    assert.doesNotMatch(contents, other);
    await fits(page);
  }
  async function empty() {
    await page.getByRole('button', {name: /^shortlist\s*0$/i}).waitFor();
    await fits(page);
  }

  await empty();
  await activate(page, /^(keep|add).*low water/i);
  await inspect(/low water/i, /high water/i);
  await page.keyboard.press('Escape');
  await activate(page, /^switch.*high water/i);
  await inspect(/high water/i, /low water/i);
  await activate(page, /^clear/i);
  if (await dialog.isVisible()) await page.keyboard.press('Escape');
  await empty();

  await activate(page, /^(keep|add).*high water/i);
  await page.getByRole('button', {name: /^shortlist\s*1$/i}).waitFor();
  await page.reload();
  await empty();
}

async function check(browser, id, width, height) {
  const page = await browser.newPage({viewport: {width, height}, offline: true});
  page.setDefaultTimeout(3000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => {
    if (message.type() === 'error') errors.push(message.text());
  });
  await page.route(/^https?:/, route => {
    errors.push('Remote request to ' + route.request().url());
    return route.abort();
  });
  try {
    await page.goto(pathToFileURL(path.join(__dirname, 'pages', id + '.html')).href);
    await fits(page);
    if (process.env.SHOTS) {
      await page.screenshot({path: path.join(process.env.SHOTS, `${id}-${width}.png`)});
    }
    await (id <= 2 ? posters : editions)(page);
  } finally {
    await page.close();
  }
  assert.deepEqual(errors, []);
}

(async () => {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM || '/tmp/chromium'});
  console.log('Chromium', browser.version());
  try {
    for (const id of [1, 2, 3, 4]) {
      for (const [width, height] of [[390, 844], [1440, 900]]) {
        const label = `Page ${id} at ${width}×${height}`;
        try {
          await check(browser, id, width, height);
          console.log(label, 'passed');
        } catch (error) {
          console.error(label, error.message);
          process.exitCode = 1;
        }
      }
    }
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
