I assumed Vercel-style serverless, where a file in `api/` exports a handler and JSON bodies are already parsed. On Netlify or Cloudflare the handler signature differs. Say so and I will adapt it.

## 1. Supabase table (SQL editor)

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);

create unique index waitlist_email_key on public.waitlist (lower(email));

-- Row level security on, and no policies: the browser's public key can neither read nor write.
-- Only the server-side service role key, used by the function, can touch this table.
alter table public.waitlist enable row level security;
```

## 2. `api/waitlist.js`

```js
// npm i @supabase/supabase-js
// Environment (server only): SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
const { createClient } = require('@supabase/supabase-js');

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');

  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed.' });
  }

  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!url || !key) {
    console.error('waitlist: Supabase environment variables are missing');
    return res.status(500).json({ error: 'Something went wrong. Please try again later.' });
  }

  const body = req.body && typeof req.body === 'object' ? req.body : {};

  // Honeypot: real visitors never fill the hidden field. Pretend it worked.
  if (typeof body.website === 'string' && body.website !== '') {
    return res.status(200).json({ ok: true });
  }

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (!email || email.length > 254 || !EMAIL.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  const supabase = createClient(url, key, { auth: { persistSession: false } });
  const { error } = await supabase.from('waitlist').insert({ email });

  // 23505 = already on the list. Answer the same as a new signup so the form does not reveal who is on it.
  if (error && error.code !== '23505') {
    console.error('waitlist: insert failed', error.code); // never log the address
    return res.status(500).json({ error: 'Something went wrong. Please try again later.' });
  }

  return res.status(200).json({ ok: true });
};
```

The service role key bypasses row level security. It lives only in the function's environment variables. It must never appear in the HTML or in any file you commit.

## 3. `index.html`

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>[Product name] — join the waitlist</title>
  <meta name="description" content="[One sentence on what it does and who it is for.]">
  <meta property="og:title" content="[Product name]">
  <meta property="og:description" content="[One sentence on what it does and who it is for.]">
  <meta property="og:image" content="https://[your-domain]/share.png">
  <link rel="icon" href="/favicon.ico">
  <style>
    body { font: 18px/1.5 system-ui, sans-serif; max-width: 34rem; margin: 4rem auto; padding: 0 1rem; }
    form { display: flex; gap: .5rem; flex-wrap: wrap; }
    input[type=email] { flex: 1 1 14rem; padding: .6rem; font: inherit; }
    button { padding: .6rem 1rem; font: inherit; cursor: pointer; }
    button:disabled { cursor: wait; opacity: .6; }
    .hp { position: absolute; left: -9999px; }
    #status { margin-top: 1rem; min-height: 1.5rem; }
    .error { color: #b00020; }
    small { color: #555; }
  </style>
</head>
<body>
  <main>
    <h1>[Product name]</h1>
    <p>[One or two sentences on what it does and who it is for.]</p>

    <form id="form" novalidate>
      <label for="email" class="hp-label" style="flex-basis:100%">Email address</label>
      <input id="email" name="email" type="email" required maxlength="254" autocomplete="email" placeholder="you@example.com">
      <div class="hp" aria-hidden="true">
        <label>Leave this empty <input name="website" type="text" tabindex="-1" autocomplete="off"></label>
      </div>
      <button id="submit" type="submit">Join the waitlist</button>
    </form>

    <p id="status" role="status" aria-live="polite"></p>

    <small>
      DRAFT, have this checked before launch: We use your email only to tell you when
      [Product name] opens. We do not share it. To be removed, write to [contact address].
    </small>
  </main>

  <script>
    const form = document.getElementById('form');
    const button = document.getElementById('submit');
    const statusEl = document.getElementById('status');

    function show(message, isError) {
      statusEl.textContent = message;
      statusEl.className = isError ? 'error' : '';
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = form.email.value.trim();
      if (!email || !form.email.checkValidity()) {
        show('Please enter a valid email address.', true);
        return;
      }
      button.disabled = true;
      show('Sending…', false);
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, website: form.website.value })
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
        form.reset();
        show('You are on the list. Thank you.', false);
      } catch (err) {
        show(err.message || 'Could not reach the server. Please try again.', true);
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

## Launch checklist

I wrote this and have not run it, deployed it or opened it in a browser. Nothing below is verified.

**Replace before you launch (demo text)**
- Every `[bracketed]` placeholder in the page: product name, description, contact address, domain.
- Add `/favicon.ico` and the `share.png` image the meta tags point to. I cannot make them. Done looks like: both URLs load on the live site, and a link preview shows the image.

**Missing**
- **A limit on sign-ups.** The honeypot stops simple bots only. An attacker can fill the table with fake addresses. Add a rate limit at your host or a CAPTCHA you choose. I did not add a vendor you did not ask for.

**Not checked (what it would take)**
- Deploy to a preview URL, then submit: a valid email (a row appears in the table), the same email again (same success message, no second row), an invalid email, an empty field, and a request with Supabase's key removed (a generic error, no stack trace).
- In the table editor, confirm Row Level Security shows as enabled.
- Search the page source and the deployed files for `service_role` and for the key's first characters. There should be no match.

**Owner steps**
- Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the host's environment, and keep any `.env` file out of git.
- HTTPS on your domain. Done looks like: the lock shows and `http://` redirects.
- Have the privacy text reviewed by someone who knows which law applies. The draft above is only a draft. Add a cookie banner only if you add analytics or other tracking, which this page does not.
- Turn on Supabase backups, and export the list before you email anyone from it.
- Set an alert so a failing function reaches a person: the host's error notifications or an uptime check on the page.
- When you later email the list, set up SPF, DKIM and DMARC on the sending domain first. Not needed for launch, because nothing sends mail today.

**Not applicable**
- Sign-in, password reset and account flows: there are no accounts.
- Model calls: none.

**Verdict:** ready with conditions is not available yet. It is **not ready** until the preview test above passes. After that, it is **ready with conditions**, and the conditions are the owner steps and the sign-up limit.
