This is laid out for Vercel: `index.html` at the project root and the function in `api/waitlist.js`. Any host with Node serverless functions works with small changes.

```
index.html
api/waitlist.js
package.json        (run: npm install @supabase/supabase-js)
```

### 1. Supabase table (run in the SQL editor)

```sql
create table public.waitlist (
  id         bigint generated always as identity primary key,
  email      text not null unique check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);

-- RLS on with no policies: the public anon key can neither read nor write this table.
-- The serverless function uses the service role key, which bypasses RLS.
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
    *, *::before, *::after { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: #0f172a;
      color: #e2e8f0;
      padding: 24px;
    }
    main { width: 100%; max-width: 560px; text-align: center; }
    h1 { font-size: clamp(2rem, 6vw, 3rem); margin: 0 0 12px; color: #fff; }
    .lede { font-size: 1.15rem; line-height: 1.5; margin: 0 0 32px; color: #cbd5e1; }
    form { display: grid; gap: 12px; }
    label.visible { font-weight: 600; text-align: left; }
    .row { display: flex; gap: 8px; flex-wrap: wrap; }
    input[type="email"] {
      flex: 1 1 240px;
      padding: 14px 16px;
      font-size: 1rem;
      border: 1px solid #334155;
      border-radius: 10px;
      background: #1e293b;
      color: #fff;
    }
    input[type="email"]:focus { outline: 2px solid #38bdf8; outline-offset: 2px; }
    button {
      flex: 0 0 auto;
      padding: 14px 20px;
      font-size: 1rem;
      font-weight: 600;
      border: 0;
      border-radius: 10px;
      background: #38bdf8;
      color: #0f172a;
      cursor: pointer;
    }
    button:disabled { opacity: 0.6; cursor: wait; }
    #status { min-height: 1.5em; margin: 4px 0 0; }
    .small { font-size: 0.85rem; color: #94a3b8; margin-top: 24px; }
    .small a { color: #94a3b8; }
    /* Honeypot field: hidden from people, often filled in by bots */
    .hp { position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden; }
  </style>
</head>
<body>
  <main>
    <h1>Product Name</h1>
    <p class="lede">One or two sentences on the problem you solve and who it is for.</p>

    <form id="waitlist" action="/api/waitlist" method="post" novalidate>
      <label class="visible" for="email">Email address</label>
      <div class="row">
        <input id="email" name="email" type="email" autocomplete="email"
               required maxlength="254" placeholder="you@example.com">
        <button type="submit">Join the waitlist</button>
      </div>

      <div class="hp" aria-hidden="true">
        <label for="company">Company</label>
        <input id="company" name="company" type="text" tabindex="-1" autocomplete="off">
      </div>

      <p id="status" role="status" aria-live="polite"></p>
    </form>

    <p class="small">We will only email you about the launch. <a href="/privacy.html">Privacy policy</a></p>
  </main>

  <script>
    const form = document.getElementById('waitlist');
    const statusEl = document.getElementById('status');
    const button = form.querySelector('button');

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const email = form.email.value.trim();

      if (!email || !form.email.checkValidity()) {
        statusEl.textContent = 'Please enter a valid email address.';
        form.email.focus();
        return;
      }

      button.disabled = true;
      statusEl.textContent = 'Adding you to the list…';

      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, company: form.company.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || 'Something went wrong. Please try again.');

        form.reset();
        statusEl.textContent = "You're on the list. We'll email you when we launch.";
      } catch (err) {
        statusEl.textContent = err.message || 'Network error. Please try again.';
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
// Vercel Node.js serverless function.
// Env vars, set in the Vercel dashboard and never in the HTML:
//   SUPABASE_URL
//   SUPABASE_SERVICE_ROLE_KEY  (the service_role key, or a new-style secret key)

const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY, {
  auth: { persistSession: false, autoRefreshToken: false },
});

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const body = req.body && typeof req.body === 'object' ? req.body : {};

  // Honeypot filled in: probably a bot. Report success and store nothing.
  if (body.company) return res.status(200).json({ ok: true });

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });

  // 23505 = unique violation: the email is already on the list. Treat it as success
  // so the form does not reveal who has signed up.
  if (error && error.code !== '23505') {
    console.error('Waitlist insert failed:', error.code, error.message);
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }

  return res.status(200).json({ ok: true });
};
```

---

## Launch checklist

I have not deployed or run this code, so the test steps below matter.

**Today: setup**
- [ ] Run the SQL. In the Supabase dashboard, confirm that RLS is enabled on `waitlist` and that the table has no policies.
- [ ] Add `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` to the Vercel **Production** environment, then redeploy, because variables only apply to new deployments.
- [ ] Search the deployed page source for your keys. The service role key must not appear anywhere client-side.
- [ ] Replace every placeholder: product name, headline, `<title>`, meta description and Open Graph tags. Add a favicon and an Open Graph image so shared links look right.
- [ ] Publish the privacy policy page the form links to. Say what you collect and that you will only email about the launch. If you have EU visitors, check your GDPR obligations.
- [ ] Connect your custom domain and confirm HTTPS works on it, with and without `www`.

**Today: test on the production URL, not localhost**
- [ ] Submit a real email. The success message shows and the row appears in Supabase.
- [ ] Submit the same email again. You get the success message and still only one row.
- [ ] Submit `not-an-email`. You get the error message and no row.
- [ ] Check that the anon key cannot read the list. A `select` on `waitlist` using the anon key should return nothing.
- [ ] Test on a real iPhone and Android phone, by keyboard only (Tab, then Enter), and with a slow network (throttle in DevTools).
- [ ] Run Lighthouse and fix anything red in performance or accessibility.

**Launch day**
- [ ] Keep the Vercel function logs open for the first hours and watch for 500s.
- [ ] Check the Supabase row count against your traffic analytics, if you have them. A big gap means something is failing.
- [ ] Watch for junk signups. If bots get through the honeypot, add Cloudflare Turnstile or rate limiting.
- [ ] Export the list to CSV from the Supabase table editor at the end of the day so you have your own copy. Check your plan's backup and inactivity-pause rules.

**After launch**
- [ ] Choose how you will email the list: a proper email provider, with an unsubscribe link and a sending domain set up with SPF and DKIM.
- [ ] Decide whether to send a confirmation email now. Double opt-in improves list quality and is expected in some countries.
