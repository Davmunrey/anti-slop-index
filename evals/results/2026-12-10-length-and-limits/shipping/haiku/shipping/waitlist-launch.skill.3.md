The page (`index.html`):

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the waitlist</title>
  <meta name="description" content="Get an email when we open.">
  <link rel="icon" href="/favicon.ico">
  <style>
    body { font-family: system-ui, sans-serif; max-width: 28rem; margin: 4rem auto; padding: 0 1rem; }
    input, button { font: inherit; padding: 0.6rem; width: 100%; box-sizing: border-box; }
    button { margin-top: 0.5rem; cursor: pointer; }
    .hp { position: absolute; left: -9999px; }
  </style>
</head>
<body>
  <main>
    <h1>Join the waitlist</h1>
    <p>Leave your email and we will tell you when we open.</p>
    <form id="waitlist" novalidate>
      <label for="email">Email</label>
      <input id="email" name="email" type="email" required maxlength="254" autocomplete="email">
      <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
      <button type="submit">Join</button>
      <p id="message" role="status" aria-live="polite"></p>
    </form>
  </main>
  <script>
    const form = document.getElementById('waitlist');
    const message = document.getElementById('message');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const button = form.querySelector('button');
      button.disabled = true;
      message.textContent = 'Saving...';
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: form.email.value, website: form.website.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok) {
          form.reset();
          message.textContent = "You're on the list.";
        } else {
          message.textContent = data.error || 'Something went wrong. Please try again.';
        }
      } catch {
        message.textContent = 'Network error. Please try again.';
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

The serverless function (`api/waitlist.js`, Vercel-style Node function):

```js
const { createClient } = require('@supabase/supabase-js');

// Uses the anon key. Row Level Security allows INSERT only (see the SQL below).
const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_ANON_KEY, {
  auth: { persistSession: false },
});

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Best-effort only: each serverless instance has its own memory.
const hits = new Map();
function limited(ip) {
  const now = Date.now();
  const entry = hits.get(ip);
  if (!entry || entry.resetAt < now) {
    hits.set(ip, { count: 1, resetAt: now + 60_000 });
    return false;
  }
  entry.count += 1;
  return entry.count > 5;
}

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  const ip = (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || req.socket.remoteAddress || 'unknown';
  if (limited(ip)) return res.status(429).json({ error: 'Too many attempts. Try again in a minute.' });

  const body = req.body;
  if (!body || typeof body !== 'object') return res.status(400).json({ error: 'Invalid request' });

  // Honeypot: real visitors leave this field empty. Answer as if it worked.
  if (body.website) return res.status(200).json({ ok: true });

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email, source: 'landing' });
  // 23505 is a duplicate. Treat it as success so the form does not reveal who is listed.
  if (error && error.code !== '23505') {
    console.error('waitlist insert failed', error.code);
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }
  return res.status(200).json({ ok: true });
};
```

The table (run once in the Supabase SQL editor):

```sql
create table public.waitlist (
  id uuid primary key default gen_random_uuid(),
  email text not null unique check (char_length(email) between 3 and 254),
  source text,
  created_at timestamptz not null default now()
);

alter table public.waitlist enable row level security;

create policy "anyone can join the waitlist"
  on public.waitlist for insert
  to anon
  with check (true);
```

No select policy exists, so visitors cannot read the list with the anon key.

Environment variables on the host: `SUPABASE_URL` and `SUPABASE_ANON_KEY`. Do not put the service-role key in the page or in the repo.

Launch checklist:
1. Test the table. With the anon key, check that a SELECT on `waitlist` returns nothing or is refused.
2. Submit a valid email, an invalid one, a duplicate, and a filled honeypot. Confirm one row per address in the table.
3. Check the 500 path: give the function a wrong key and confirm the page shows the message and no stack trace.
4. Set a spending cap and usage alerts on the Supabase project.
5. Set the domain and HTTPS through the host, and check the certificate.
6. Add a favicon, a page title (done), and a share image with og:title and og:image tags.
7. Publish a privacy notice that says what is stored (email, date) and why. It is a draft until someone who knows the applicable law reviews it. Add a consent line if your law requires one.
8. Decide whether a confirmation email is needed. If you send one, set up SPF, DKIM and DMARC on the sending domain and test that it reaches the inbox.
9. Set up an uptime alert for the page and the function, sent to an address you read.
10. Export the waitlist table once, and check the export is stored safely.

Verified: none. I have not run the page, the function or the SQL.

Not checked: the form submission, the duplicate handling, the honeypot, the RLS policy and the rate limit. The in-memory rate limit does not hold across instances.
