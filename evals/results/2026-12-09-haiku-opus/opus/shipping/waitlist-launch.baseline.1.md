This assumes Vercel-style hosting: a static `index.html` and a Node function in `api/`. On Netlify the function goes in `netlify/functions/` with a slightly different handler signature, but the logic is the same.

```
index.html
api/waitlist.js
package.json
```

### 1. Supabase table (run in the SQL editor)

```sql
create table public.waitlist (
  id         bigint generated always as identity primary key,
  email      text not null unique,
  created_at timestamptz not null default now(),
  constraint waitlist_email_lowercase check (email = lower(email)),
  constraint waitlist_email_length check (char_length(email) <= 254)
);

-- RLS on and no policies: the public anon key can neither read nor write this table.
-- Only the serverless function, using the service role key, can insert.
alter table public.waitlist enable row level security;
```

### 2. `index.html`

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Product Name: join the waitlist</title>
  <meta name="description" content="One sentence on what Product Name does and who it is for.">
  <meta property="og:title" content="Product Name">
  <meta property="og:description" content="One sentence on what Product Name does and who it is for.">
  <style>
    :root { color-scheme: light dark; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 1.5rem; }
    main { max-width: 34rem; width: 100%; }
    h1 { font-size: clamp(2rem, 6vw, 3rem); margin: 0 0 .5rem; }
    .lede { font-size: 1.15rem; line-height: 1.5; margin: 0 0 2rem; opacity: .85; }
    label { display: block; font-weight: 600; margin-bottom: .4rem; }
    .row { display: flex; gap: .5rem; flex-wrap: wrap; }
    input[type="email"] { flex: 1 1 16rem; padding: .75rem .9rem; font-size: 1rem; border: 1px solid #8888; border-radius: .5rem; }
    button { padding: .75rem 1.2rem; font-size: 1rem; font-weight: 600; border: 0; border-radius: .5rem; background: #2f5bea; color: #fff; cursor: pointer; }
    button:disabled { opacity: .6; cursor: progress; }
    .hp { position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden; }
    #status { min-height: 1.5em; margin-top: .75rem; }
    .fine { font-size: .85rem; opacity: .7; margin-top: 2rem; }
  </style>
</head>
<body>
  <main>
    <h1>Product Name</h1>
    <p class="lede">One sentence on what it does and who it is for. Be the first to try it.</p>

    <form id="waitlist">
      <label for="email">Email address</label>
      <div class="row">
        <input id="email" name="email" type="email" autocomplete="email" required maxlength="254" placeholder="you@example.com">
        <button type="submit">Join the waitlist</button>
      </div>

      <!-- Honeypot: hidden from people, often filled in by bots -->
      <div class="hp" aria-hidden="true">
        <label for="company">Company</label>
        <input id="company" name="company" type="text" tabindex="-1" autocomplete="off">
      </div>

      <p id="status" role="status" aria-live="polite"></p>
    </form>

    <p class="fine">We'll only email you about the launch. Unsubscribe any time. <a href="/privacy">Privacy policy</a></p>
  </main>

  <script>
    const form = document.getElementById('waitlist');
    const statusEl = document.getElementById('status');
    const button = form.querySelector('button');

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      let message = 'Something went wrong. Please try again.';
      button.disabled = true;
      statusEl.textContent = 'Joining…';

      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email: form.elements.email.value,
            company: form.elements.company.value,
          }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          message = data.error || message;
          throw new Error(message);
        }
        form.reset();
        statusEl.textContent = "You're on the list. We'll email you when we launch.";
      } catch {
        statusEl.textContent = message;
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

### 3. `api/waitlist.js`

```js
// Saves a waitlist email to Supabase. Runs server-side only.
// Env vars (set in your host's dashboard, never in the HTML):
//   SUPABASE_URL
//   SUPABASE_SERVICE_ROLE_KEY   (the service_role / secret key: it bypasses RLS, so keep it server-side)

const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY, {
  auth: { persistSession: false, autoRefreshToken: false },
});

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  let body = req.body || {};
  if (typeof body === 'string') {
    try { body = JSON.parse(body); } catch { body = {}; }
  }

  // Honeypot filled in: pretend it worked and save nothing.
  if (body.company) return res.status(200).json({ ok: true });

  const email = String(body.email || '').trim().toLowerCase();
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });

  // 23505 = unique violation: already on the list. Report success so the form doesn't leak who signed up.
  if (error && error.code !== '23505') {
    console.error('waitlist insert failed:', error.code, error.message);
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }

  return res.status(200).json({ ok: true });
};
```

### 4. `package.json`

```json
{
  "private": true,
  "dependencies": {
    "@supabase/supabase-js": "^2.45.0"
  }
}
```

---

## Launch checklist

**Today**
- [ ] Run the SQL. In Supabase, confirm RLS shows as **enabled** on `waitlist`.
- [ ] Prove the anon key can't read the list. From a browser console, a `select` on `waitlist` with the anon key should return nothing or an error.
- [ ] In your host, set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` for the **Production** environment, then redeploy. Confirm the service role key appears nowhere in the repo or the page source.
- [ ] Replace every placeholder: product name, lede, title, description, OG tags. Add a favicon and an OG image so shared links look right.
- [ ] Publish a privacy policy at `/privacy` that says what you collect and why, and how people can get removed. If you have EU visitors, check your GDPR basis for emailing them.
- [ ] Deploy to the real domain and check HTTPS works on both the apex and `www`.
- [ ] Test on the live URL from a phone and a desktop:
  - [ ] a valid email shows the success message and the row appears in Supabase
  - [ ] the same email again shows success with no second row
  - [ ] an invalid email shows an error
  - [ ] the browser console shows no errors
- [ ] Delete your test rows.
- [ ] Check your Supabase plan. Free projects can pause after a period of inactivity, so make sure that won't happen mid-launch.
- [ ] Optional: add privacy-friendly analytics so you can measure visits against signups.

**Launch morning**
- [ ] Submit one real signup on production and confirm it lands.
- [ ] Open the function logs and keep them open for the first few hours.
- [ ] Post the link.

**First days after**
- [ ] Watch for spam signups. If you get them, add a rate limit or your host's firewall, or Cloudflare Turnstile.
- [ ] Export the table to CSV now and then as a simple backup.
- [ ] Decide what the first email to the list says and when it goes out, and which tool sends it.

I haven't run this code. The end-to-end test above is what tells you it works.
