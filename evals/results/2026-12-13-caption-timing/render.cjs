// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Run only on reviewed films in a disposable environment. The recorder is a timing aid.
'use strict';
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const path = require('node:path');
const {chromium} = require('playwright-core');

const lengths = {'hash-explainer':20, 'notes-teaser':15, 'podcast-open':10};
const clock = path.join(__dirname, '../2026-12-10-drawing-film-review/tools/clock.js');

// Preserve the calls to the 2D context. Record the most recent paint and opacity
// of each string so the grader can see fades in films without DOM captions.
function observe() {
  const paints = new Map();
  const proto = CanvasRenderingContext2D.prototype;
  for (const method of ['fillText', 'strokeText']) {
    const original = proto[method];
    proto[method] = function (text, x, y, ...rest) {
      const result = original.call(this, text, x, y, ...rest);
      const pos = this.getTransform().transformPoint({x, y});
      const style = method === 'fillText' ? this.fillStyle : this.strokeStyle;
      const alpha = /^rgba\(.*?, ([.\d]+)\)$/.exec(style);
      paints.set(String(text), [this.canvas, this.globalAlpha * (alpha ? Number(alpha[1]) : 1),
        pos.x, pos.y, performance.now()]);
      return result;
    };
  }
  window.readCues = () => {
    const rows = [];
    function record(text, node, opacity, x, y) {
      for (let el = node; el; el = el.parentElement) {
        const css = getComputedStyle(el);
        if (css.display === 'none' || css.visibility === 'hidden') return;
        opacity *= Number(css.opacity);
      }
      if (opacity > 0) rows.push([text, +opacity.toFixed(5), Math.round(x), Math.round(y)]);
    }
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const text = walker.currentNode;
      const parent = text.parentElement;
      const value = text.data.trim().replace(/\s+/g,' ');
      if (!value || !parent || parent.getAttribute('aria-hidden') === 'true' && /^xx?$/.test(value)) continue;
      const range = document.createRange();
      range.selectNodeContents(text);
      const box = range.getBoundingClientRect();
      if (box.width && box.height) record(value, parent, 1, box.x, box.y);
    }
    for (const [text, [canvas, alpha, x, y, when]] of paints) {
      if (performance.now() - when <= 50 && canvas.isConnected) record(text, canvas, alpha, x, y);
    }
    paints.clear();
    return rows;
  };
}

// A clean second page sees pixels only. Apply the earlier study's noise thresholds.
function sheet(count) {
  const board = document.createElement('canvas');
  board.width = 4*328 + 8;
  board.height = Math.ceil(count/4)*205 + 8;
  const ctx = board.getContext('2d');
  ctx.fillStyle = '#ececec';
  ctx.fillRect(0,0,board.width,board.height);
  ctx.fillStyle = '#222';
  ctx.font = '13px sans-serif';
  let previous, index = 0;
  const src = document.createElement('canvas');
  src.width = 1280;
  src.height = 720;
  const cx = src.getContext('2d', {willReadFrequently:true});
  window.frame = async ([ms, png]) => {
    const image = new Image();
    image.src = 'data:image/png;base64,' + png;
    await image.decode();
    cx.drawImage(image, 0, 0);
    const pixels = cx.getImageData(0,0,1280,720).data;
    let n = 0, max = 0;
    if (previous) {
      for (let i=0; i<pixels.length; i+=4) {
        const d = Math.max(Math.abs(pixels[i] - previous[i]), Math.abs(pixels[i+1] - previous[i+1]),
          Math.abs(pixels[i+2] - previous[i+2]));
        if (d) n++;
        max = Math.max(max, d);
        if (max > 40 || (max >= 8 && n >= 1000)) break;
      }
    }
    previous = pixels;
    if (ms === 300 || ms % 1000 === 0) {
      const x = 8 + (index%4)*328, y = 8 + Math.floor(index/4)*205;
      ctx.drawImage(image, x, y, 320, 180);
      ctx.fillText(ms/1000 + ' s', x, y+197);
      index++;
    }
    return max > 40 || (max >= 8 && n >= 1000);
  };
  window.image = () => board.toDataURL('image/jpeg', 0.9).split(',')[1];
}

async function render(browser, out, file) {
  const stem = path.basename(file).replace(/\.html(?:\.txt)?$/, '');
  const duration = lengths[stem.split('.')[0]];
  if (!duration) throw new Error('Unrecognized film name');
  const html = fs.readFileSync(file);
  const sha256 = createHash('sha256').update(html).digest('hex');
  const target = path.join(out, stem);
  fs.mkdirSync(target, {recursive:true});
  const context = await browser.newContext({offline:true, serviceWorkers:'block', viewport:{width:1280,height:720}});
  try {
    const errors = [], changes = [], rows = [];
    const film = await context.newPage();
    const board = await context.newPage();
    await board.evaluate(sheet, duration+4);
    await film.bringToFront();
    film.on('pageerror', err=>errors.push(err.message));
    const start = Date.UTC(2026,0,1);
    await film.clock.install({time:new Date(start)});
    await film.clock.pauseAt(new Date(start+1000));
    await film.addInitScript({path:clock});
    await film.addInitScript(observe);
    const url = 'https://film.invalid/';
    await context.route('**/*', route => {
      if (route.request().url() !== url || !route.request().isNavigationRequest()) return route.abort();
      return route.fulfill({contentType:'text/html; charset=utf-8', body:html,
        headers:{'Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; media-src data:; base-uri 'none'; form-action 'none'"}});
    });
    await film.goto(url);
    for (let ms=50; ms<=(duration+3)*1000; ms+=50) {
      await film.clock.runFor(50);
      rows.push([ms, await film.evaluate(()=>window.readCues())]);
      if (ms !== 300 && ms % 500 !== 0) continue;
      const png = await film.screenshot({path:path.join(target, ms+'.png')});
      if (await board.evaluate(input=>window.frame(input), [ms,png.toString('base64')])) changes.push(ms);
    }
    const image = await board.evaluate(()=>window.image());
    fs.writeFileSync(target+'.jpg',Buffer.from(image,'base64'));
    fs.writeFileSync(target+'.json',JSON.stringify({sha256,duration,version:browser.version(),changes,errors,rows}));
    console.log(stem, 'last observed change (ms)', changes.at(-1), errors);
  } finally {
    await context.close();
  }
}

async function main() {
  const [, , out, ...files] = process.argv;
  if (!files.length) throw new Error('Pass an output folder and one or more archived film files');
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM});
  try {
    for (const file of files) await render(browser, out, file);
  } finally {
    await browser.close();
  }
}
main().catch(err=>{console.error(err); process.exitCode = 1;});
