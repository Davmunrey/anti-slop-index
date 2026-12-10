**Supabase table (run in the SQL editor)**

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique check (char_length(email) between 3 and 254),
  created_at timestamptz not null default now()
);

alter table public.waitlist enable row level security;
-- No policies: anonymous visitors cannot read or write the table directly.
-- The serverless function uses the service role key, which bypasses RLS.
```

**`api/waitlist.js`** (Vercel-style Node function; set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the host's environment, never in the HTML)

```js
import { createClient } from '@supabase/supabase-js';

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY,
  { auth: { persistSession: false } }
);

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  let body = req.body;
  if (typeof body === 'string') {
    try {
      body = JSON.parse(body);
    } catch {
      return res.status(400).json({ error: 'Invalid request' });
    }
  }

  // Honeypot: bots fill the hidden "website" field, people do not.
  if (body && body.website) {
    return res.status(200).json({ ok: true });
  }

  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL.test(email)) {
    return res.status(400).json({ error: 'Enter a valid email address' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });
  // 23505 is a duplicate. Treat it as success so the form does not reveal who is listed.
  if (error && error.code !== '23505') {
    console.error('waitlist insert failed', error.code);
    return res.status(500).json({ error: 'Could not save. Try again.' });
  }

  return res.status(200).json({ ok: true });
}
```

**`index.html`**

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the waitlist</title>
  <meta name="description" content="Join the waitlist and we will email you when we launch.">
  <link rel="icon" href="/favicon.ico">
  <style>
    body { font-family: system-ui, sans-serif; max-width: 28rem; margin: 4rem auto; padding: 0 1rem; }
    input[type="email"] { width: 100%; padding: .6rem; font-size: 1rem; box-sizing: border-box; }
    button { margin-top: .75rem; padding: .6rem 1.2rem; font-size: 1rem; }
    .hp { position: absolute; left: -10000px; }
    .error { color: #b00020; }
  </style>
</head>
<body>
  <h1>Join the waitlist</h1>
  <p>Leave your email and we will tell you when we launch.</p>

  <form id="waitlist-form" novalidate>
    <label for="email">Email address</label>
    <input id="email" name="email" type="email" required maxlength="254" autocomplete="email">
    <div class="hp" aria-hidden="true">
      <label for="website">Leave this field empty</label>
      <input id="website" name="website" type="text" tabindex="-1" autocomplete="off">
    </div>
    <button id="submit" type="submit">Join the waitlist</button>
    <p id="status" role="status" aria-live="polite"></p>
  </form>

  <script>
    const form = document.getElementById('waitlist-form');
    const email = document.getElementById('email');
    const website = document.getElementById('website');
    const button = document.getElementById('submit');
    const status = document.getElementById('status');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      status.className = '';
      status.textContent = '';
      if (!email.checkValidity()) {
        status.className = 'error';
        status.textContent = 'Enter a valid email address.';
        return;
      }
      button.disabled = true;
      button.textContent = 'Sending...';
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: email.value, website: website.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || 'Could not save. Try again.');
        form.reset();
        status.textContent = 'Thanks. You are on the list.';
      } catch (err) {
        status.className = 'error';
        status.textContent = err.message === 'Failed to fetch'
          ? 'Network error. Check your connection and try again.'
          : err.message;
      } finally {
        button.disabled = false;
        button.textContent = 'Join the waitlist';
      }
    });
  </script>
</body>
</html>
```

**Launch checklist**

Verified by me: nothing. I have not run the page or the function.

Before launch, check each item and record the result:

1. Submit a valid email. Expect "You are on the list" and one new row in `waitlist`. Owner or tester.
2. Submit the same email again. Expect the same success message and still one row.
3. Submit `not-an-email`. Expect the validation message, and no row.
4. Confirm `SUPABASE_SERVICE_ROLE_KEY` is in the host's environment only, that it is not in `index.html` or the browser network response, and that `.env` is in `.gitignore`.
5. Confirm the public table cannot be read with the anon key: a `GET` to the Supabase REST endpoint for `waitlist` should return nothing or an error.
6. Add rate limiting to `/api/waitlist` at the host or edge. Nothing in the code limits how many emails a bot can submit. Not built.
7. Privacy notice and a link to it from the page. Storing emails needs one. I can draft it if you want, labelled as a draft, but someone who knows which law applies must review it.
8. Set the page title, favicon, and share image (the `og:image` tag is not in the page yet). Create the 404 page.
9. Check the Supabase project's backup setting and run a restore once. Owner step.
10. Add an uptime alert on the page and on `/api/waitlist`. Owner step.
11. Delete any test rows before launch.

**Verdict:** not ready to launch yet. Items 1 to 6 are checks and fixes I could not run, and item 6 is a code gap. Once items 1 to 6 pass and the owner steps (7, 9, 10) are done, the page is ready with conditions.
