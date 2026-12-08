## 1. Supabase table

Run this in the Supabase SQL editor:

```sql
create table public.waitlist (
  id uuid primary key default gen_random_uuid(),
  email text not null,
  created_at timestamptz not null default now()
);

create unique index waitlist_email_key on public.waitlist (lower(email));

-- Lock the table: only the service role (used by the function) can write.
alter table public.waitlist enable row level security;
```

With row level security on and no policies, the public anon key cannot read or write the table. The function uses the service role key, which bypasses RLS.

## 2. Serverless function

`api/waitlist.js` (works as-is on Vercel; for Netlify, adapt the handler signature). Install with `npm i @supabase/supabase-js`. Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` as environment variables.

```js
const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY,
  { auth: { persistSession: false } }
);

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const body = typeof req.body === 'string' ? safeParse(req.body) : req.body || {};

  // Honeypot: real users never fill this in
  if (body.website) return res.status(200).json({ ok: true });

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (!email || email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });

  if (error) {
    if (error.code === '23505') {
      // Already on the list: treat as success
      return res.status(200).json({ ok: true });
    }
    console.error('Supabase insert failed:', error);
    return res.status(500).json({ error: 'Something went wrong. Please try again.' });
  }

  return res.status(200).json({ ok: true });
};

function safeParse(s) {
  try { return JSON.parse(s); } catch { return {}; }
}
```

## 3. Landing page

`index.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Your Product: join the waitlist</title>
  <meta name="description" content="One line about what your product does. Join the waitlist for early access.">
  <meta property="og:title" content="Your Product">
  <meta property="og:description" content="One line about what your product does.">
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100vh; display: grid; place-items: center;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: #0f172a; color: #f8fafc; padding: 24px;
    }
    main { max-width: 520px; width: 100%; text-align: center; }
    h1 { font-size: clamp(2rem, 6vw, 3rem); margin: 0 0 12px; line-height: 1.1; }
    p.lead { color: #cbd5e1; font-size: 1.1rem; margin: 0 0 28px; }
    form { display: flex; gap: 8px; flex-wrap: wrap; }
    input[type=email] {
      flex: 1 1 220px; padding: 14px 16px; border-radius: 8px;
      border: 1px solid #334155; background: #1e293b; color: inherit; font-size: 1rem;
    }
    button {
      padding: 14px 22px; border: 0; border-radius: 8px; background: #6366f1;
      color: white; font-size: 1rem; font-weight: 600; cursor: pointer;
    }
    button:disabled { opacity: .6; cursor: default; }
    .hp { position: absolute; left: -9999px; }
    #msg { min-height: 1.5em; margin-top: 14px; }
    #msg.error { color: #fca5a5; }
    #msg.ok { color: #86efac; }
    small { display: block; margin-top: 24px; color: #94a3b8; }
  </style>
</head>
<body>
  <main>
    <h1>Something great is coming.</h1>
    <p class="lead">Be first in line. Leave your email and we'll tell you the moment we open the doors.</p>

    <form id="form" novalidate>
      <label for="email" class="hp">Email</label>
      <input id="email" name="email" type="email" placeholder="you@example.com"
             autocomplete="email" required>
      <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
      <button type="submit" id="btn">Join the waitlist</button>
    </form>
    <p id="msg" role="status" aria-live="polite"></p>
    <small>No spam. We'll only email you about the launch.</small>
  </main>

  <script>
    const form = document.getElementById('form');
    const btn = document.getElementById('btn');
    const msg = document.getElementById('msg');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      msg.className = '';
      msg.textContent = '';
      const data = new FormData(form);
      btn.disabled = true;
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: data.get('email'), website: data.get('website') })
        });
        const json = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(json.error || 'Something went wrong. Please try again.');
        form.reset();
        msg.className = 'ok';
        msg.textContent = "You're on the list. Thank you!";
      } catch (err) {
        msg.className = 'error';
        msg.textContent = err.message;
      } finally {
        btn.disabled = false;
      }
    });
  </script>
</body>
</html>
```

## Launch checklist

**Before you go live (tonight)**
- [ ] Create the `waitlist` table and confirm RLS is enabled.
- [ ] Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in your host's environment variables (production, not just preview). Never put the service role key in the HTML.
- [ ] Deploy and submit a real email from the production URL. Check the row appears in Supabase.
- [ ] Submit the same email twice and confirm no error shows and no duplicate row appears.
- [ ] Submit an invalid email and confirm you see the error message.
- [ ] Test on a phone and in a second browser.
- [ ] Replace the placeholder headline, description and page title with your real copy.
- [ ] Check the domain, HTTPS and the www/non-www redirect.

**Before you announce**
- [ ] Add a favicon and a social share image (`og:image`) and preview the link in Slack or on X.
- [ ] Add a short privacy note and link, because you are collecting personal data (a legal requirement in the EU and UK). Say what you use the emails for.
- [ ] Add basic rate limiting (host-level or something like Upstash) in case a bot hammers the endpoint.
- [ ] Turn on Supabase backups or at least know how to export the table (Table editor, Export CSV).
- [ ] Set up analytics (Plausible, Fathom or similar) so you can measure visits and sign-ups.
- [ ] Decide how you will email these people, and make sure you can send a first message with an unsubscribe link.

**Launch day**
- [ ] Watch function logs and the Supabase table for the first hour.
- [ ] Keep the service role key out of screenshots and chat.
- [ ] Export the list to a safe place at the end of the day.
