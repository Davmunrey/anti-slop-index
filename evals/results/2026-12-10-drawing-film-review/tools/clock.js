// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Davmunrey and the Anti-Slop Index contributors
// Injected first into a copy of a page before headless Chrome renders a frame.
// Headless Chrome's virtual time advances timers and performance.now(), but its
// animation clock stays still and it draws few frames. So this script:
// - runs requestAnimationFrame callbacks from 16 ms timers;
// - sets every CSS, Web and SMIL animation to the time since it began;
// - fires animationend and transitionend itself, on time, and drops Chrome's late copies.
(function () {
  var fps = 16;
  var nextId = 1, timers = {};
  window.requestAnimationFrame = function (cb) {
    var id = nextId++;
    timers[id] = setTimeout(function () { delete timers[id]; cb(performance.now()); }, fps);
    return id;
  };
  window.cancelAnimationFrame = function (id) { clearTimeout(timers[id]); delete timers[id]; };

  ['animationend', 'transitionend'].forEach(function (type) {
    window.addEventListener(type, function (e) {
      if (e.isTrusted) e.stopImmediatePropagation();
    }, true);
  });

  var seen = new Map(), ended = new Set();
  var t0 = performance.now();
  var probe = null, count = 0;

  function fireEnd(a, end) {
    var target = a.effect && a.effect.target;
    if (!target) return;
    if (typeof CSSAnimation !== 'undefined' && a instanceof CSSAnimation) {
      target.dispatchEvent(new AnimationEvent('animationend',
        {animationName: a.animationName, elapsedTime: end / 1000, bubbles: true}));
    } else if (typeof CSSTransition !== 'undefined' && a instanceof CSSTransition) {
      target.dispatchEvent(new TransitionEvent('transitionend',
        {propertyName: a.transitionProperty, elapsedTime: end / 1000, bubbles: true}));
    }
  }

  function tick() {
    var now = performance.now();
    var list = document.getAnimations ? document.getAnimations() : [];
    for (var i = 0; i < list.length; i++) {
      var a = list[i];
      if (!seen.has(a)) seen.set(a, now);
      if (ended.has(a)) continue;
      try {
        if (a.playState === 'paused' && !a.__clock) continue;  // paused by the page itself
        a.__clock = true;
        a.pause();
        var t = (now - seen.get(a)) * (a.playbackRate || 1);
        var end = a.effect ? a.effect.getComputedTiming().endTime : Infinity;
        if (isFinite(end) && t >= end) {
          a.currentTime = end; a.play(); a.finish(); ended.add(a);
          fireEnd(a, end);
        } else {
          a.currentTime = t;
        }
        var el = a.effect && a.effect.target;
        if (el) getComputedStyle(el).getPropertyValue('opacity');
      } catch (e) {}
    }
    var svgs = document.querySelectorAll('svg');
    for (var j = 0; j < svgs.length; j++) {
      try { svgs[j].pauseAnimations(); svgs[j].setCurrentTime((now - t0) / 1000); } catch (e) {}
    }
    if (document.body) {
      if (!probe) {
        probe = document.createElement('div');
        probe.setAttribute('aria-hidden', 'true');
        probe.style.cssText = 'position:fixed;left:0;top:0;height:1px;opacity:0;' +
          'pointer-events:none;color:transparent;font:1px monospace';
        document.body.appendChild(probe);
      }
      count++;
      probe.textContent = count % 2 ? 'x' : 'xx';
      probe.style.width = (count % 2) + 1 + 'px';
      void document.body.offsetHeight;
    }
    setTimeout(tick, fps);
  }
  setTimeout(tick, 0);
})();
