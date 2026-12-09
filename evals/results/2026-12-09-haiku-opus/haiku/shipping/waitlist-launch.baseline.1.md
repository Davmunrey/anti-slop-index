**1. `index.html`**

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Join the waitlist</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 480px; margin: 4rem auto; padding: 0 1rem; }
    form { display: flex; gap: .5rem; }
    input[type="email"] { flex: 1; padding: .6rem; font-size: 1rem; }
    button { padding: .6rem 1rem; font-size: 1rem; cursor: pointer; }
    #message { margin-top: 1rem; min-height: 1.5rem; }
  </style>
</head>
<body>
  <h1>Be first to know when we launch</h1>
  <p>Leave your email and we will tell you the day we go live.</p>

  <form id="waitlist-form" novalidate>
    <label for="email" class="visually-hidden">Email address</label>
    <input id="email" name="email" type="email" placeholder="you@example.com" required maxlength="254" autocomplete="email" />
    <button type="submit">Join</button>
  </form>
  <p id="message" role="status" aria-live="polite"></p>

  <script>
    const form = document.getElementById('waitlist-form');
    const input = document.getElementById('email');
    const message = document.getElementById('message');

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      message.textContent = '';
      const email = input.value.trim();
      if (!input.checkValidity()) {
        message.textContent = 'Please enter a valid email address.';
        return;
      }
      const button = form.querySelector('button');
      button.disabled = true;
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email }),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok) {
          message.textContent = "Thanks! You're on the list.";
          form.reset();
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

**2. `api/waitlist.js`** (Node serverless function; Vercel-style `(req, res)` handler; reads `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` from environment variables)

```js
// api/waitlist.js
// Requires: npm install @supabase/supabase-js
// Table (run once in the Supabase SQL editor):
//   create table waitlist (
//     id bigint generated always as identity primary key,
//     email text not null unique,
//     created_at timestamptz not null default now()
//   );

const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_KEY, {
  auth: { persistSession: false },
});

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

module.exports = async (req, res) => {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  let body = req.body;
  if (typeof body === 'string') {
    try { body = JSON.parse(body); } catch { body = null; }
  }
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';

  if (!email || email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });

  if (error && error.code === '23505') {
    // Already on the list: treat as success so the form does not reveal who signed up.
    return res.status(200).json({ ok: true });
  }
  if (error) {
    console.error('Waitlist insert failed', error);
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }
  return res.status(201).json({ ok: true });
};
```

Keep the service-role key on the server only. Do not put it in `index.html`.

**Launch checklist**

- [ ] Create the `waitlist` table in Supabase, with row-level security enabled. The serverless function uses the service key, so it can insert without a public write policy.
- [ ] Set `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` in the hosting provider's environment settings, then redeploy.
- [ ] Deploy and test the page on a real phone and a desktop: valid email, invalid email, duplicate email, and a network failure.
- [ ] Confirm a test row appears in Supabase, then delete it.
- [ ] Check that the service key does not appear in the browser (view source and the network tab).
- [ ] Add rate limiting or a bot check (for example a honeypot field or Cloudflare Turnstile) to stop spam sign-ups.
- [ ] Add a privacy notice near the form that says what you do with emails, and a way to unsubscribe or be removed.
- [ ] Set up a welcome or launch email, and confirm your email tool can read the list.
- [ ] Add analytics or a page-view counter if you want to measure sign-ups.
- [ ] Set a custom domain and HTTPS, and check the page title and social preview.
- [ ] Set up an alert or check for failed inserts, and make a plan for the day you export the list.
- [ ] Have a backup contact in case the page goes down on launch day.
