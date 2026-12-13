// SPDX-License-Identifier: Apache-2.0
(() => {
  // Preserve incoming links from the original one-page index.
  const hash = location.hash;
  if (/^#(index|area-[\w-]+|left-out|license)(\?|$)/.test(hash)) {
    location.replace('directory/' + hash);
    return;
  }
  if (/^#(skills|skill-[\w-]+)$/.test(hash)) {
    location.replace('skills/' + hash);
    return;
  }
  if (hash === '#scorer') return location.replace('review/');

  // Use the same review controls for the short demo and for a manually edited condition.
  const demo = document.getElementById('try-review');
  const playground = document.getElementById('playground');
  demo.hidden = playground.hidden;
  demo.onclick = () => {
    document.getElementById('run-check').click();
    document.getElementById('apply-rule').focus({preventScroll:true});
    playground.scrollIntoView({block:'start'});
  };

  const proof = document.querySelector('.proof');
  const advance = proof.querySelector('.advance');
  const modes = proof.querySelector('.modes');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let article = proof.querySelector('article:not([hidden])');
  let edited = false, override = false, tick = 0;
  proof.querySelector('.toolbar').hidden = false;

  // Move only the retained words. Both versions take up space in the same grid cell,
  // so reading geometry here never shifts the footer or changes the scroll range.
  function showEdit(next, animate = true) {
    const original = article.querySelector('.original');
    const revised = article.querySelector('.revised');
    const from = next ? original : revised;
    const to = next ? revised : original;
    const parts = version => [...version.querySelectorAll('.keep > span, .result > span > span, .result > code > span')];
    const moving = animate && !motion.matches && typeof to.animate === 'function';
    for (const animation of article.getAnimations?.({subtree:true}) || []) animation.cancel();
    const positions = moving ? parts(from).map(word => word.getBoundingClientRect()) : [];
    from.setAttribute('aria-hidden', 'true');
    to.setAttribute('aria-hidden', 'false');
    advance.setAttribute('aria-pressed', String(next));
    advance.querySelector('span').textContent = next ? 'Show Draft' : 'Show Edit';
    edited = next;
    if (!moving) return;
    const words = parts(to);
    const targets = words.map(word => word.getBoundingClientRect());
    for (let i = 0; i < words.length; i++) {
      const first = positions[i], last = targets[i];
      if (!first || !last.width) continue;
      const x = first.left - last.left, y = first.top - last.top;
      // Relative positioning preserves line wrapping, spaces and native text selection.
      words[i].animate([{left:x+'px',top:y+'px'}, {left:'0px',top:'0px'}],
        {duration:380,easing:'cubic-bezier(.32,.72,0,1)'});
    }
    for (const el of to.querySelectorAll('h2,.why')) el.animate({opacity:[0,1]}, {duration:300});
  }

  function draw(progress) {
    advance.style.setProperty('--remaining', 1-progress);
    const marks = [...article.querySelectorAll('.cut')];
    marks.forEach((mark,i) => {
      // A paused scroll must never leave half a phrase marked for deletion.
      mark.classList.toggle('marked', progress * marks.length >= i + .5);
    });
  }

  // Follow normal scrolling. No pinning, autoplay, wheel interception or forced stops.
  let position = 0, lastFrame = 0;
  function update(now = performance.now()) {
    tick = 0;
    if (motion.matches || override) return draw(1);
    const room = document.documentElement.scrollHeight - innerHeight;
    if (room < 48) return draw(1);
    const goal = Math.max(0, Math.min(1, scrollY / room));
    // Keep a fast flick from skipping the marks. A full stroke takes at most 240ms.
    const delta = Math.max(0, Math.min(40, now - lastFrame)) / 240;
    lastFrame = now;
    position += Math.max(-delta, Math.min(delta, goal - position));
    if (Math.abs(goal - position) > .001) schedule();
    const progress = position;
    draw(edited ? 1 : Math.min(1,1/article.querySelectorAll('.cut').length + progress * 1.3));
    if (progress >= .75 && !edited) showEdit(true);
    else if (progress <= .49 && edited) showEdit(false);
  }
  function schedule() {
    if (!tick) tick = requestAnimationFrame(update);
  }
  proof.classList.add('active');
  showEdit(false,false);
  update();
  window.addEventListener('scroll', () => {
    if (scrollY <= 0) { override = false; position = 0; }
    schedule();
  }, {passive:true});
  window.addEventListener('resize', schedule);
  motion.addEventListener?.('change',schedule);
  advance.onclick = () => {
    override = true;
    draw(1);
    showEdit(!edited);
  };
  for (const button of modes.children) {
    button.onclick = () => {
      if (button.getAttribute('aria-pressed') === 'true') return;
      for (const choice of modes.children) {
        choice.setAttribute('aria-pressed',String(choice===button));
        document.getElementById(choice.getAttribute('aria-controls')).hidden = choice!==button;
      }
      article = document.getElementById(button.getAttribute('aria-controls'));
      override = scrollY > 0;
      showEdit(false,false);
      update();
    };
  }
  function enableCopy(button, code, status, message) {
    button.hidden = false;
    button.disabled = false;
    button.onclick = async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        status.textContent = message;
      } catch {
        const field = document.createElement('input');
        field.readOnly = true;
        field.value = code.textContent;
        field.setAttribute('aria-label', button.getAttribute('aria-label') || 'Copy the replay command');
        status.replaceChildren(field);
        field.focus();
        field.select();
      }
    };
  }
  enableCopy(document.getElementById('copy-compare'), document.getElementById('compare-command'),
    document.getElementById('compare-state'), 'Copied. Run it at the root of your trusted clone.');
  enableCopy(document.getElementById('copy-replay'), document.querySelector('.replay code'),
    document.getElementById('replay-state'), 'Copied. Run it from the project root.');
  enableCopy(document.querySelector('.command'), document.querySelector('.command code'),
    document.getElementById('install-state'), 'Copied. Run it in your project and choose the skills you want.');

  const modal = document.getElementById('preview');
  const frame = modal.querySelector('iframe');
  const close = modal.querySelector('button');
  // Load the scorer only on demand. Retain the draft until the visitor leaves.
  if (!modal.showModal || location.protocol === 'file:') return;
  function show() {
    modal.showModal();
    close.focus();
  }
  for (const link of document.querySelectorAll('a[href^="review/"]')) {
    if (link.hash && !link.hash.startsWith('#demo-') && link.hash !== '#blank') continue;
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
      event.preventDefault();
      if (!frame.hasAttribute('src')) frame.src = link.href;
      else if (link.hash.startsWith('#demo-')) {
        // The editor asks before replacing any user-written text.
        frame.contentWindow.postMessage({example:link.hash.slice(6)},location.origin);
      }
      show();
    });
  }
  window.addEventListener('message', event => {
    if (event.origin === location.origin && event.source === frame.contentWindow &&
        event.data?.closeEditor === true && modal.open) modal.close();
  });
  close.onclick = () => modal.close();
  modal.onclose = () => {
    document.getElementById('start').textContent = 'Return to Draft';
  };
})();
