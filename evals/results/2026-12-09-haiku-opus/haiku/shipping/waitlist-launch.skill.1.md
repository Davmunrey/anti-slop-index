# Waitlist page and serverless function (Supabase)

Environment (set in the host's settings, never committed):
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY` (server only)

Install: `npm install @supabase/supabase-js`

## Supabase table

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique check (char_length(email) between 3 and 254),
  source text,
  created_at timestamptz not null default now()
);

alter table public.waitlist enable row level security;
-- No policies. The browser roles (anon, authenticated) cannot read or write.
-- The service role key used by the function bypasses RLS.
```

## Serverless function

```js
// api/waitlist.js
const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY, {
  auth: { persistSession: false },
});

const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,253}\.[^\s@]{2,}$/;

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const body = req.body && typeof req.body === 'object' ? req.body : {};

  // Honeypot: real visitors leave the hidden "website" field empty.
  if (body.website) {
    return res.status(200).json({ ok: true });
  }

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email, source: 'landing' });

  if (error) {
    // 23505 is a unique violation: the address is already on the list. Say the same as a success.
    if (error.code === '23505') {
      return res.status(200).json({ ok: true });
    }
    console.error('waitlist insert failed', error.code);
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }

  return res.status(201).json({ ok: true });
};
```

## Landing page

```html
<!-- index.html -->
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the waitlist</title>
  <meta name="description" content="Join the waitlist to get early access.">
  <link rel="icon" href="/favicon.ico">
  <meta property="og:title" content="Join the waitlist">
  <meta property="og:description" content="Join the waitlist to get early access.">
  <meta property="og:image" content="/share.png">
  <style>
    body { font-family: system-ui, sans-serif; max-width: 28rem; margin: 4rem auto; padding: 0 1rem; }
    form { display: flex; gap: .5rem; flex-wrap: wrap; }
    input[type="email"] { flex: 1 1 16rem; padding: .6rem; font-size: 1rem; }
    button { padding: .6rem 1rem; font-size: 1rem; cursor: pointer; }
    button:disabled { opacity: .6; cursor: default; }
    .honeypot { position: absolute; left: -9999px; }
  </style>
</head>
<body>
  <h1>Get early access</h1>
  <p>Leave your email and we will tell you when we open.</p>

  <form id="waitlist-form" novalidate>
    <label for="email" class="visually-hidden">Email address</label>
    <input id="email" name="email" type="email" required autocomplete="email" placeholder="you@example.com">
    <input class="honeypot" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <button type="submit">Join the waitlist</button>
  </form>
  <p id="status" role="status" aria-live="polite"></p>

  <script>
    const form = document.getElementById('waitlist-form');
    const status = document.getElementById('status');
    const button = form.querySelector('button');

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      status.textContent = '';
      const email = form.email.value.trim();
      if (!email) {
        status.textContent = 'Enter your email address.';
        return;
      }
      button.disabled = true;
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, website: form.website.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok) {
          form.reset();
          status.textContent = 'Thanks. You are on the list.';
        } else {
          status.textContent = data.error || 'Something went wrong. Please try again.';
        }
      } catch {
        status.textContent = 'Could not reach the server. Check your connection and try again.';
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

## Launch checklist

Not checked. I read the code and did not run it. Each item is a step for you unless marked as code.

1. Confirm the table has RLS on and no policies. In Supabase, try reading and inserting with the anon key. Both should fail.
2. Store `SUPABASE_SERVICE_ROLE_KEY` in the host's environment settings. Check `.env` is in `.gitignore`. The key must never appear in the HTML.
3. Test the form on a live preview: a valid email, an invalid one, the same email twice, and an empty field. Check that each row appears once in the table.
4. Add a rate limit on `/api/waitlist` at the host or firewall. The function has none, so a bot can fill the table.
5. Point your domain at the host, and confirm HTTPS works.
6. Create `favicon.ico` and `share.png`. Both paths are referenced but the files are not in this code.
7. Write a privacy notice that says what you store and why. If you collect emails from people in the EU or UK, a lawyer should review it. A draft is labelled as a draft.
8. Check the page on a phone and with a screen reader.
9. Check the function's error logs after launch.
10. Confirm Supabase backups for your plan, and do one test restore.
11. Set a spending alert on the host and Supabase if you have one.

Verdict: the code is simple and the table is locked down, but I have not tested either. Items 1 to 3 should be done before the page goes live. Item 4 is a blocker if you expect any traffic from bots.
