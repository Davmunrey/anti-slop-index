Assumptions: the page is hosted on Vercel (the function sits at `api/waitlist.js`; on another host the folder and export shape differ). Supabase holds a table called `waitlist`. The function is the only thing that writes to it, using the service-role key, which stays in a server environment variable.

**1. SQL, run once in the Supabase SQL editor**

```sql
create table if not exists public.waitlist (
  id         bigint generated always as identity primary key,
  email      text not null check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);
create unique index if not exists waitlist_email_key on public.waitlist (lower(email));
alter table public.waitlist enable row level security;
-- No policies on purpose: the public anon key can neither read nor write this table.
```

**2. `index.html`**

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>YOUR PRODUCT: one line on what it does</title>
  <meta name="description" content="REPLACE: one sentence on what it does and who it is for.">
  <meta property="og:title" content="YOUR PRODUCT">
  <meta property="og:description" content="REPLACE">
  <meta property="og:image" content="https://YOUR-DOMAIN/share.png">
  <link rel="icon" href="/favicon.ico">
  <style>
    body { font: 16px/1.5 system-ui, sans-serif; max-width: 34rem; margin: 4rem auto; padding: 0 1rem; }
    input, button { font: inherit; padding: .6rem .8rem; }
    input[type=email] { width: 100%; box-sizing: border-box; margin-bottom: .6rem; }
    .hp { position: absolute; left: -9999px; }
    [role=status], [role=alert] { margin-top: 1rem; }
  </style>
</head>
<body>
  <main>
    <h1>REPLACE: your headline</h1>
    <p>REPLACE: one or two sentences.</p>
    <form id="f" novalidate>
      <label for="email">Email address</label>
      <input id="email" name="email" type="email" autocomplete="email" required maxlength="254">
      <div class="hp" aria-hidden="true">
        <label>Leave this empty <input name="website" tabindex="-1" autocomplete="off"></label>
      </div>
      <button id="btn" type="submit">Join the waitlist</button>
      <p><small>We use your email only to tell you when we launch. <a href="/privacy.html">Privacy notice</a></small></p>
    </form>
    <p id="msg" role="status" aria-live="polite"></p>
  </main>
  <script>
    const f = document.getElementById('f'), msg = document.getElementById('msg'), btn = document.getElementById('btn');
    f.addEventListener('submit', async (e) => {
      e.preventDefault();
      msg.removeAttribute('role'); msg.setAttribute('role', 'status');
      const email = f.email.value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { msg.textContent = 'Enter a valid email address.'; return; }
      btn.disabled = true; msg.textContent = 'Sending…';
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, website: f.website.value }),
        });
        if (res.ok) { msg.textContent = 'You are on the list. Thank you.'; f.reset(); }
        else if (res.status === 429) msg.textContent = 'Too many tries. Please wait a minute.';
        else if (res.status === 400) msg.textContent = 'That email address does not look right.';
        else throw new Error('server');
      } catch {
        msg.setAttribute('role', 'alert');
        msg.textContent = 'Something went wrong. Please try again in a moment.';
      } finally { btn.disabled = false; }
    });
  </script>
</body>
</html>
```

**3. `api/waitlist.js`**

```js
// Environment variables on the host: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
// No build step, no library: Supabase's REST endpoint is called directly.
const EMAIL = /^[^\s@]{1,64}@[^\s@]{1,255}\.[^\s@]{2,}$/;

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const { email, website } = req.body && typeof req.body === 'object' ? req.body : {};
  if (website) return res.status(200).json({ ok: true }); // honeypot: pretend it worked
  if (typeof email !== 'string' || email.length > 254 || !EMAIL.test(email.trim())) {
    return res.status(400).json({ error: 'Invalid email' });
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const r = await fetch(`${process.env.SUPABASE_URL}/rest/v1/waitlist`, {
      method: 'POST',
      headers: {
        apikey: process.env.SUPABASE_SERVICE_ROLE_KEY,
        Authorization: `Bearer ${process.env.SUPABASE_SERVICE_ROLE_KEY}`,
        'Content-Type': 'application/json',
        Prefer: 'return=minimal',
      },
      body: JSON.stringify({ email: email.trim().toLowerCase() }),
      signal: controller.signal,
    });
    // 409 means the email is already on the list. Say the same thing as for a new address.
    if (r.ok || r.status === 409) return res.status(200).json({ ok: true });
    console.error('supabase insert failed', { status: r.status });
    return res.status(502).json({ error: 'Could not save' });
  } catch (err) {
    console.error('waitlist error', { name: err.name });
    return res.status(502).json({ error: 'Could not save' });
  } finally {
    clearTimeout(timer);
  }
};
```

**Launch checklist**

Scope as I read it: one public page, no accounts, one table that holds email addresses (personal data), no model calls, no payments. I have not run any of this, so no item below is verified yet.

Do before launch (the code can close these):
1. Not checked: run the journey. Submit a valid email and confirm the row appears in Supabase. Then submit the same email again, an invalid one, an empty one, and one with the honeypot filled. Turn off the network and confirm the error message shows.
2. Missing: rate limit on `/api/waitlist`. Anyone can fill the table or run up your function usage. Use your host's built-in rate limiting or firewall rule if it has one; an in-memory counter does not work across serverless instances. The honeypot stops only simple bots.
3. Not checked: the service-role key is set only in the host's server environment. Open the page source and the network tab and confirm the key is nowhere in what the browser receives, and that it is not in git.
4. Not checked: the table has row level security on, with no policies. In the Supabase table view, confirm the setting, then try reading the table with the public anon key and expect an empty or denied result.
5. Missing: replace every `REPLACE` and placeholder in the page, plus the title, the favicon and the share image. Send the link to a chat app and check the preview.
6. Missing: a `/privacy.html` page, which the form links to. Draft it to say what you collect (email), why, how long you keep it, who processes it (Supabase and your host) and how to ask for removal. Mark it a draft until someone who knows which law applies has read it. Do not add a cookie banner unless you add cookies or trackers. This page sets none.
7. Missing: a way to remove an address on request. At minimum, a mailbox someone reads and the SQL `delete from waitlist where lower(email) = lower('...')`.

Owner steps (outside the code), with what done looks like:
- DNS and certificate: the domain loads over HTTPS with no warning, and `www` and the bare domain both work.
- Spending cap and usage alert on the host and on Supabase. Done looks like: a limit or alert is shown in each billing page.
- Uptime alert on the page and on `/api/waitlist` (a `POST` check, or an alert on function errors), sent to an address someone reads. Done looks like: you receive a test alert.
- Error alerts from the function logs go to a person. Check the logs contain no email addresses; the code above does not log them.
- Backups: Supabase backups are on for your plan, and you have restored one at least once into a scratch project. If you have not, say so on the day: it is a known gap, not a verified check.
- If you plan to email the list later, set up SPF, DKIM and DMARC on the sending domain before that first send. Not needed for the page itself.

Not applicable: sign-in, password reset, email verification and account deletion (no accounts), model calls, payments.

Verdict as it stands: not ready, because nothing has been run and the table can be flooded. Ready with conditions once items 1 to 7 pass and only the owner steps remain. A launch date tomorrow changes which conditions you carry, not whether a check has passed.
