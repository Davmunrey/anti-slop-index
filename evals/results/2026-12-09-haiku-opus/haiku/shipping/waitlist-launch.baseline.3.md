Below are the page, the serverless function and the table. The function uses the Supabase service key, which bypasses row-level security, so it must live only in the server environment.

**Table (run once in the Supabase SQL editor):**

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique check (char_length(email) <= 254),
  source text,
  created_at timestamptz not null default now()
);

alter table public.waitlist enable row level security;
-- No policies: anonymous visitors cannot read or write the table directly.
```

**Page: `index.html`**

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the waitlist</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 420px; margin: 4rem auto; padding: 0 1rem; }
    form { display: flex; gap: .5rem; flex-wrap: wrap; }
    input[type=email] { flex: 1 1 220px; padding: .6rem; font-size: 1rem; }
    button { padding: .6rem 1rem; font-size: 1rem; cursor: pointer; }
    #message { min-height: 1.5em; }
    .hp { position: absolute; left: -9999px; }
  </style>
</head>
<body>
  <h1>Be first to know</h1>
  <p>Leave your email and we will tell you when we open.</p>

  <form id="waitlist">
    <label for="email" class="hp">Email</label>
    <input type="email" id="email" name="email" required maxlength="254" placeholder="you@example.com">
    <input type="text" name="website" class="hp" tabindex="-1" autocomplete="off">
    <button type="submit">Join</button>
  </form>
  <p id="message" role="status"></p>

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
          body: JSON.stringify({
            email: form.email.value.trim(),
            website: form.website.value,
          }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || 'Something went wrong. Try again.');
        message.textContent = "You're on the list. Thank you!";
        form.reset();
      } catch (err) {
        message.textContent = err.message;
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

**Serverless function: `api/waitlist.js`** (Vercel-style; uses `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`)

```js
const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY,
  { auth: { persistSession: false } }
);

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

module.exports = async (req, res) => {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  let body = req.body;
  if (typeof body === 'string') {
    try { body = JSON.parse(body); } catch { body = {}; }
  }
  body = body || {};

  // Honeypot: real visitors leave this empty. Pretend success for bots.
  if (body.website) return res.status(200).json({ ok: true });

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (!email || email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Enter a valid email address.' });
  }

  const { error } = await supabase
    .from('waitlist')
    .insert({ email, source: 'landing' });

  // 23505 = unique violation: already on the list. Say the same as a new signup.
  if (error && error.code !== '23505') {
    console.error('Waitlist insert failed', error);
    return res.status(500).json({ error: 'Could not save your email. Try again.' });
  }

  return res.status(200).json({ ok: true });
};
```

Install with `npm i @supabase/supabase-js`. Set the two environment variables in the hosting dashboard, not in the page or the repository.

**Launch checklist for tomorrow**
1. Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in production, then confirm the service key is not in the built HTML or the browser's network responses.
2. Submit a real email on the live URL, confirm the row appears in the `waitlist` table, and submit the same email again to check the duplicate case.
3. Test the form on a phone and check the error message when the network is off.
4. Confirm the domain uses HTTPS and that the function is deployed to production, not preview.
5. Add a privacy notice and a line saying what the emails are used for. Confirm the consent wording with whoever handles your privacy requirements.
6. Decide how you will send launch emails, and have an unsubscribe method ready.
7. Add a rate limit on the function (for example, the host's built-in limits or a counter in Supabase).
8. Set the page title, description and social preview tags.
9. Turn on Supabase backups or confirm your plan includes them, and export the list once tomorrow as a copy.
10. Set up an alert or a daily check that new rows are arriving.
