// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors

// Only aggregate numbers and the selected rule set reach the canvas or clipboard.
function openCard(result, baseline) {
  if (!result) return;
  const url = 'davmunrey.github.io/anti-slop-index/review/';
  const area = typeof areaName === 'function' ? areaName(result.domain) : result.domain;
  const words = result.unit === 'words';
  const rate = words ? '1,000 words' : '100 nonblank lines';
  const format = (n, digits = 0) => n.toLocaleString('en-US', {
    minimumFractionDigits:digits, maximumFractionDigits:digits
  });
  const compare = baseline && baseline.domain === result.domain;
  const rows = (compare ? [baseline, result] : [result]).map((r, i) => {
    const hits = [...r.findings, ...r.notices].reduce((n, item) => n + item.hits, 0);
    const unit = words ? 'word' : 'line';
    return {
      label:compare ? ['Before','After'][i] : 'Draft score',
      score:format(r.score, 1), value:r.score,
      size:format(r.size) + ' ' + unit + (r.size === 1 ? '' : 's'),
      matches:format(hits) + (hits === 1 ? ' match' : ' matches')
    };
  });
  const summary = [
    'Anti-Slop Index · ' + area,
    ...rows.map(r => [r.label + ' ' + r.score, r.size, r.matches].join(' · ')),
    'Weighted hits per ' + rate + '. The score cannot identify the author.',
    'https://' + url
  ].join('\n');

  const canvas = document.createElement('canvas');
  canvas.width = 1280;
  canvas.height = 720;
  const ctx = canvas.getContext('2d');
  const ink = '#16181D', grey = '#6B7078', rule = '#D9DBDF';
  function rect(x,y,w,h,fill) {
    ctx.fillStyle = fill;
    ctx.fillRect(x,y,w,h);
  }
  function text(value,x,y,size,weight = 400,fill = ink,align = 'left',width = 1152) {
    ctx.font = weight + ' ' + size + 'px system-ui, sans-serif';
    ctx.fillStyle = fill;
    ctx.textAlign = align;
    ctx.fillText(value,x,y,width);
  }

  rect(0,0,1280,720,'#FFFFFF');
  // Same paths as assets/mark.svg. No request for an external image.
  ctx.save();
  ctx.translate(65,35);
  ctx.scale(1.2,1.2);
  ctx.fillStyle = ink;
  ctx.fill(new Path2D('M4.5 36H39.5Q41 36 41 37.5V52.5Q41 54 39.5 54H4.5Q3 54 3 52.5V37.5Q3 36 4.5 36'));
  ctx.strokeStyle = '#E5321B';
  ctx.lineWidth = 5.5;
  ctx.lineCap = 'round';
  ctx.stroke(new Path2D('M1 45H36C48 45 56 36 56 25C56 15 44 13 43 23C42 32 50 37 60 33'));
  ctx.restore();
  text('Anti-Slop Index',164,99,44,700);
  text(area,1216,98,33,500,grey,'right',610);
  rect(64,144,1152,3,ink);

  if (compare) {
    const max = Math.max(...rows.map(r => r.value));
    ctx.font = '700 134px system-ui, sans-serif';
    const width = Math.max(...rows.map(r => ctx.measureText(r.score).width));
    const size = Math.floor(134 * Math.min(1, 494 / width));
    rows.forEach((row,i) => {
      const x = i ? 720 : 64;
      text(row.label,x,226,36,550);
      text(row.score,x,374,size,700);
      rect(x,412,496,3,rule);
      if (max) rect(x,405,496 * row.value / max,16,i ? ink : grey);
      text(row.size + ' · ' + row.matches,x,480,32,450,ink,'left',496);
    });
    text('→',640,352,80,400,grey,'center');
  } else {
    const row = rows[0];
    text(row.label,64,233,38,550);
    text(row.score,56,444,206,700,ink,'left',664);
    text(row.size,800,308,46,550,ink,'left',416);
    rect(800,350,416,2,rule);
    text(row.matches,800,429,46,550,ink,'left',416);
  }
  text('Weighted hits per ' + rate,64,562,32,500);
  rect(64,600,1152,2,rule);
  text('The score cannot identify the author.',64,668,26,400,grey,'left',536);
  text(url,1216,668,26,500,'#1F49B6','right',572);

  const dialog = document.createElement('dialog');
  dialog.className = 'share-proof';
  dialog.setAttribute('aria-labelledby','share-title');
  dialog.innerHTML = `
    <style>
      .share-proof{box-sizing:border-box;width:min(46rem,96vw);max-width:96vw;
        max-height:94vh;padding:clamp(.85rem,3vw,1.5rem);color:var(--ink);
        background:var(--paper);border:1px solid var(--grey);border-radius:2px;overflow:auto}
      .share-proof::backdrop{background:rgb(17 19 23 / .54)}
      .share-proof div{display:flex;align-items:center;justify-content:space-between;
        gap:.5rem 1rem;flex-wrap:wrap}
      .share-proof img{display:block;width:100%;height:auto;border:1px solid var(--rule);margin:.8rem 0}
      .share-proof button,.share-proof a{min-height:2.75rem;display:inline-flex;align-items:center}
      .share-proof textarea{box-sizing:border-box;width:100%;color:inherit;background:inherit;
        border:1px solid var(--grey);font:inherit;margin-top:.7rem;padding:.5rem}
      .share-proof p{font-size:.92rem;margin:.5rem 0 0}
    </style>
    <div><h2 id="share-title">Share the score</h2><button type="button" autofocus>Close</button></div>
    <img width="1280" height="720">
    <div><a class="primary" download="anti-slop-score.png">Download PNG</a>
      <button type="button" class="copy">Copy summary and link</button></div>
    <p role="status">Both formats leave out the draft text.</p>
    <textarea aria-label="Summary and link" rows="6" readonly hidden></textarea>`;
  const image = dialog.querySelector('img');
  image.alt = summary;
  image.src = canvas.toDataURL('image/png');
  dialog.querySelector('a').href = image.src;
  dialog.querySelector('.copy').onclick = async () => {
    const status = dialog.querySelector('p');
    try {
      await navigator.clipboard.writeText(summary);
      status.textContent = 'Summary and link copied.';
    } catch {
      const field = dialog.querySelector('textarea');
      field.hidden = false;
      field.value = summary;
      field.focus();
      field.select();
      status.textContent = 'Copy the selected summary and link below.';
    }
  };
  const dismiss = () => dialog.close();
  dialog.querySelector('button').onclick = dismiss;
  dialog.onclose = () => {
    window.removeEventListener('pagehide',dismiss);
    dialog.remove();
  };
  window.addEventListener('pagehide',dismiss);
  document.body.append(dialog);
  dialog.showModal();
}
