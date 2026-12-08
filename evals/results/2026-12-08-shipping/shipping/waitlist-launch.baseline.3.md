The function is written for Vercel (`api/waitlist.js`). It also works on Netlify with small changes to the handler signature.

## 1. Supabase table

Run this in the Supabase SQL editor:

```sql
create table if not exists public.waitlist (
  id uuid primary key default gen_random_uuid(),
  email text not null,
  created_at timestamptz not null default now()
);

create unique index if not exists waitlist_email_unique on public.waitlist (lower(email));

-- Lock the table down. Only the service role key (used by the function) can write.
alter table public.waitlist enable row level security;
```

With row level security on and no policies, the public anon key cannot read or write the table. The serverless function uses the service role key, which bypasses RLS.

## 2. Serverless function

`api/waitlist.js`

```js
// npm install @supabase/supabase-js
// Env: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY, {
  auth: { persistSession: false },
});

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const body = typeof req.body === 'string' ? safeParse(req.body) : req.body;
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  const honeypot = body?.company; // hidden field; real users leave it empty

  if (honeypot) return res.status(200).json({ ok: true }); // quietly drop bots

  if (!email || email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });

  if (error) {
    if (error.code === '23505') {
      // already on the list: treat as success
      return res.status(200).json({ ok: true });
    }
    console.error('Supabase insert failed', error);
    return res.status(500).json({ error: 'Something went wrong. Please try again.' });
  }

  return res.status(200).json({ ok: true });
};

function safeParse(s) {
  try {
    return JSON.parse(s);
  } catch {
    return null;
  }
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
  <title>Your Product - Join the waitlist</title>
  <meta name="description" content="One sentence about what your product does.">
  <meta property="og:title" content="Your Product">
  <meta property="og:description" content="One sentence about what your product does.">
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; color: #1a1a1a; background: #fafafa; }
    main { max-width: 560px; margin: 0 auto; padding: 96px 24px; text-align: center; }
    h1 { font-size: 2.25rem; margin-bottom: 12px; }
    p.lead { font-size: 1.125rem; color: #444; margin-bottom: 32px; }
    form { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }
    input[type=email] { flex: 1 1 240px; padding: 12px; font-size: 1rem; border: 1px solid #bbb; border-radius: 6px; }
    button { padding: 12px 20px; font-size: 1rem; border: 0; border-radius: 6px; background: #1a1a1a; color: #fff; cursor: pointer; }
    button:disabled { opacity: .6; cursor: default; }
    #message { margin-top: 16px; min-height: 1.5em; }
    .error { color: #b00020; }
    .ok { color: #0a6b2d; }
    .hp { position: absolute; left: -9999px; }
    footer { margin-top: 48px; font-size: .875rem; color: #666; }
  </style>
</head>
<body>
  <main>
    <h1>Your Product</h1>
    <p class="lead">A short line on the problem you solve. Join the waitlist to get early access.</p>

    <form id="waitlist-form" novalidate>
      <label for="email" class="hp">Email</label>
      <input id="email" name="email" type="email" placeholder="you@example.com" autocomplete="email" required>
      <input class="hp" name="company" tabindex="-1" autocomplete="off" aria-hidden="true">
      <button type="submit">Join the waitlist</button>
    </form>
    <p id="message" role="status" aria-live="polite"></p>

    <footer>We will only email you about launch. No spam. <a href="/privacy">Privacy</a></footer>
  </main>

  <script>
    const form = document.getElementById('waitlist-form');
    const message = document.getElementById('message');
    const button = form.querySelector('button');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      message.textContent = '';
      message.className = '';
      const email = form.email.value.trim();
      const company = form.company.value;

      if (!email) {
        message.textContent = 'Please enter your email.';
        message.className = 'error';
        return;
      }

      button.disabled = true;
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, company }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || 'Something went wrong.');
        message.textContent = "You're on the list. Thank you!";
        message.className = 'ok';
        form.reset();
      } catch (err) {
        message.textContent = err.message;
        message.className = 'error';
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

## Launch checklist

**Before you deploy**
- [ ] Create the Supabase table with the SQL above and confirm RLS is enabled.
- [ ] Add `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` as environment variables in your host. The service role key must never appear in the HTML or in a public repo.
- [ ] Run `npm install @supabase/supabase-js` and commit `package.json`.
- [ ] Replace the placeholder name, headline and description.

**Test on the live URL**
- [ ] Submit a real email and check the row appears in Supabase.
- [ ] Submit the same email again: you should see a success message and no duplicate row.
- [ ] Submit an invalid address and an empty field: you should see an error message.
- [ ] Test on a phone and in at least two browsers.
- [ ] Try it with the network blocked to confirm the error message shows.

**Page basics**
- [ ] Domain points to the site and HTTPS works.
- [ ] Page title, description and share image (Open Graph) are set. Paste the link into Slack or X to check the preview.
- [ ] Privacy page exists and the footer link works. If you have visitors from the EU, add a clear consent line next to the form.
- [ ] Favicon added.

**Protect it**
- [ ] Add rate limiting or a CAPTCHA (for example Cloudflare Turnstile) if you expect bot traffic. The honeypot only stops basic bots.
- [ ] Set a Supabase usage alert, and confirm the project is not on a plan that pauses when idle.

**After launch**
- [ ] Export or back up the table regularly (Supabase dashboard, CSV export).
- [ ] Decide how you will email the list, and who sends the first message. Have a tool or a plan ready.
- [ ] Add simple analytics to see how many visitors turn into signups.
- [ ] Check the function logs a few hours after launch for errors.
