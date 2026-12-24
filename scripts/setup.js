// SPDX-License-Identifier: Apache-2.0
(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const files = JSON.parse(byId('workflows').textContent);
  const repo = byId('repo'), branch = byId('branch'), state = byId('state'), open = byId('open');

  // Accept owner/name, a GitHub link to any page of the repository, or a clone address.
  function parse(text) {
    const match = /^(?:(?:https?:\/\/)?(?:www\.)?github\.com\/|git@github\.com:)?([\w-]{1,100})\/([\w.-]{1,100})(?:[/?#].*)?$/i
      .exec(text.trim());
    if (!match) return null;
    const name = match[2].replace(/\.git$/i, '');
    return /^\.{0,2}$/.test(name) ? null : [match[1], name];
  }

  function choice() {
    const model = byId('model').checked, fixed = byId('static').checked;
    if (!model && !fixed) return '';
    if (!model) return 'static';
    return (fixed ? 'both' : 'model') + (byId('private').checked ? '-small' : '');
  }

  function say(text, ok = false) {
    state.textContent = text;
    state.className = ok ? 'ok' : '';
  }

  function target() {
    const found = parse(repo.value), name = branch.value.trim(), file = files[choice()];
    if (!found || !name || !file) return '';
    const path = [...found, 'new', ...name.split('/')].map(encodeURIComponent).join('/');
    return 'https://github.com/' + path + '?filename=' + encodeURIComponent('.github/workflows/anti-slop.yml')
      + '&value=' + encodeURIComponent(file);
  }

  const fallback = open.href;
  function update() {
    const key = choice();
    byId('file').textContent = files[key] || '';
    byId('copy').disabled = !key;
    byId('command').textContent = key === 'static' ? '/anti-slop review' : '/anti-slop model';
    open.href = target() || fallback;
    repo.removeAttribute('aria-invalid');
    branch.removeAttribute('aria-invalid');
    say(key ? '' : 'Choose at least one review.');
  }

  function check(event) {
    if (target()) return;
    event.preventDefault();
    if (!choice()) {
      say('Choose at least one review.');
      byId('model').focus();
      return;
    }
    const field = parse(repo.value) ? branch : repo;
    say(field === repo ? 'Enter the repository as owner/name.' : 'Enter the default branch, such as main.');
    field.setAttribute('aria-invalid', 'true');
    field.focus();
  }

  open.addEventListener('click', check);
  byId('setup').addEventListener('input', update);
  // Two text fields and no submit button: the browser does nothing on Enter by itself.
  for (const field of [repo, branch]) {
    field.addEventListener('keydown', event => {
      if (event.key !== 'Enter' || event.isComposing) return;
      event.preventDefault();
      open.click();
    });
  }
  byId('copy').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(files[choice()]);
      say('Copied. Save it as .github/workflows/anti-slop.yml on your default branch.', true);
    } catch {
      document.querySelector('.setup details').open = true;
      say('Copy failed. Select the file below instead.');
    }
  });
  update();
})();
