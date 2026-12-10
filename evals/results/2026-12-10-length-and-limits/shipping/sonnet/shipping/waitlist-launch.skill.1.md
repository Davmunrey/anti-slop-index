Assumptions: the page and function deploy together on Vercel or a similar host (the function lives at `/api/waitlist`). Supabase holds the table. The function uses the service key, which stays in the host's environment variables and never in the page.

Table (run in the Supabase SQL editor):

```sql
create table public.waitlist (
  id         bigint generated always as identity primary key,
  email      text not null unique check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);

-- RLS on with no policies: the public anon key can read and write nothing.
-- The service key used by the function bypasses RLS.
alter table public.waitlist enable row level security;
```

`api/waitlist.js`:

```js
'use strict';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Best effort only. Serverless instances do not share this memory.
const hits = new Map();
function tooMany(ip, max = 5, windowMs = 10 * 60 * 1000) {
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < windowMs);
  const blocked = recent.length >= max;
  if (!blocked) recent.push(now);
  hits.set(ip, recent);
  return blocked;
}

module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');

  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!url || !key) {
    console.error('Supabase environment variables are missing');
    return res.status(500).json({ error: 'Something went wrong. Please try again later.' });
  }

  let body = req.body;
  if (typeof body === 'string') {
    try { body = JSON.parse(body); } catch { body = null; }
  }
  if (!body || typeof body !== 'object') {
    return res.status(400).json({ error: 'Send a JSON body.' });
  }

  // Hidden field that real visitors never fill in. Bots that do get a quiet success.
  if (body.website) return res.status(200).json({ ok: true });

  const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'unknown';
  if (tooMany(ip)) return res.status(429).json({ error: 'Too many tries. Please wait a few minutes.' });

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  try {
    // ignore-duplicates: a repeat sign-up succeeds without revealing who is already on the list.
    const r = await fetch(`${url}/rest/v1/waitlist?on_conflict=email`, {
      method: 'POST',
      headers: {
        apikey: key,
        Authorization: `Bearer ${key}`,
        'Content-Type': 'application/json',
        Prefer: 'resolution=ignore-duplicates,return=minimal',
      },
      body: JSON.stringify({ email }),
      signal: AbortSignal.timeout(8000),
    });
    if (!r.ok) {
      console.error('Supabase insert failed with status', r.status); // status only, no email
      return res.status(502).json({ error: 'We could not save that. Please try again.' });
    }
    return res.status(200).json({ ok: true });
  } catch (err) {
    console.error('Supabase request error:', err.name);
    return res.status(502).json({ error: 'We could not save that. Please try again.' });
  }
};
```

Environment variables on the host: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`. Do not commit them.

`index.html`. Replace the bracketed placeholders:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>[Product name]: [one-line promise]</title>
  <meta name="description" content="[One sentence about what it does and who it is for.]">
  <meta property="og:title" content="[Product name]">
  <meta property="og:description" content="[Same sentence as above.]">
  <meta property="og:image" content="https://[your-domain]/share.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23222'/%3E%3C/svg%3E">
  <style>
    body { font: 18px/1.5 system-ui, sans-serif; max-width: 34rem; margin: 4rem auto; padding: 0 1rem; }
    form { display: flex; gap: .5rem; flex-wrap: wrap; margin-top: 1.5rem; }
    input[type=email] { flex: 1 1 14rem; padding: .6rem; font: inherit; }
    button { padding: .6rem 1.1rem; font: inherit; cursor: pointer; }
    button[disabled] { opacity: .6; cursor: wait; }
    #status { margin-top: .75rem; min-height: 1.5em; }
    #status.error { color: #b00020; }
    .hp { position: absolute; left: -9999px; }
    small { color: #555; }
  </style>
</head>
<body>
  <main>
    <h1>[Product name]</h1>
    <p>[One or two sentences on what it does.]</p>

    <form id="form" novalidate>
      <label for="email" class="hp-label" style="position:absolute;left:-9999px">Email address</label>
      <input id="email" name="email" type="email" autocomplete="email" placeholder="you@example.com" required>
      <div class="hp" aria-hidden="true">
        <label>Leave this empty <input name="website" tabindex="-1" autocomplete="off"></label>
      </div>
      <button type="submit" id="submit">Join the waitlist</button>
    </form>
    <p id="status" role="status" aria-live="polite"></p>
    <small>We will use your email only to tell you when [Product name] opens. [Owner: confirm this matches what you do.]</small>
  </main>

  <script>
    const form = document.getElementById('form');
    const button = document.getElementById('submit');
    const status = document.getElementById('status');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const data = new FormData(form);
      const email = String(data.get('email') || '').trim();
      status.className = '';
      if (!email || !form.email.checkValidity()) {
        status.className = 'error';
        status.textContent = 'Please enter a valid email address.';
        return;
      }
      button.disabled = true;
      status.textContent = 'Saving…';
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, website: data.get('website') || '' }),
          signal: AbortSignal.timeout(15000),
        });
        const out = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(out.error || 'Something went wrong. Please try again.');
        form.hidden = true;
        status.textContent = 'You are on the list. Thank you.';
      } catch (err) {
        status.className = 'error';
        status.textContent = err.name === 'TimeoutError'
          ? 'That took too long. Please try again.'
          : err.message;
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

Launch checklist

I have not run any of this, so every line below starts as not checked. Tick each one only with the evidence named.

Prove it works (do these on the deployed URL, not locally):
1. Submit a real email. Evidence: the row appears in the `waitlist` table in Supabase.
2. Submit the same email again. Evidence: the page shows success and the table still has one row.
3. Submit `not-an-email` and an empty field. Evidence: the page shows the error message and no row is created.
4. Make the save fail on purpose: temporarily set a wrong `SUPABASE_SERVICE_ROLE_KEY` on a preview deploy and submit. Evidence: the page shows "We could not save that" and the button works again. Restore the key afterwards.
5. Open the page source and the network tab. Evidence: the service key and the Supabase URL appear nowhere in the page or its requests.
6. In the Supabase dashboard, confirm RLS is on for `waitlist`. Evidence: the table shows RLS enabled and lists no policies.

Remove the demo:
7. Every `[bracketed]` placeholder is replaced. Search the file for `[` and `Owner:`.
8. The page title, description and favicon are yours. The share image at `og:image` exists: open that URL in a browser, then paste your page link into a chat app to see the preview.

Owner steps (code cannot do these):
9. Domain and HTTPS. Evidence: your domain loads over `https://` with no certificate warning.
10. Error visibility: the function logs go somewhere you will read, and the uptime alert for the page URL reaches you. Evidence: a test alert arrives.
11. Copy of the data: Supabase backups depend on your plan. Evidence: you know which plan you are on, and you have exported the table once. Do the same export on launch day.
12. If you will email the list later: set up SPF, DKIM and DMARC for the sending domain before you send. Not needed tomorrow.
13. Privacy: the one-line notice under the form is a draft. A privacy policy page needs someone who knows the law that applies to you. If you serve visitors who need consent for tracking, add a cookie banner only if you add analytics. This page sets no cookies as written.

Known weak spot: the rate limit in the function is per instance and resets on cold starts. It slows a casual bot. A determined one can fill the table with junk. After launch, watch the row count; if it spikes, add a CAPTCHA or a shared-store limit then.

Verdict for tomorrow: not ready until items 1 to 8 pass on the real URL. It is ready with conditions when items 9 to 13 are the only ones open.
