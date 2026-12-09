Assumptions: hosted on Vercel (the function lives in `api/waitlist.js`), Supabase for storage, no accounts, and no emails sent to the list yet. On Netlify the handler signature changes; the rest holds.

### 1. Table (run once in the Supabase SQL editor)

```sql
create table public.waitlist (
  id         bigint generated always as identity primary key,
  email      text not null unique check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);

-- RLS on with no policies: the public (anon/publishable) key can neither read nor write.
-- Only the serverless function, using the secret key, can insert.
alter table public.waitlist enable row level security;
```

### 2. `index.html`

Every `[bracketed]` text is for you to replace before launch.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>[Product name]: [one-line promise]</title>
  <meta name="description" content="[One sentence: what it does and who it is for.]">
  <meta property="og:title" content="[Product name]">
  <meta property="og:description" content="[The same sentence as the description.]">
  <meta property="og:image" content="https://[your-domain]/og.png">
  <meta property="og:url" content="https://[your-domain]/">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <style>
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 1.5rem;
           font-family: system-ui, sans-serif; color: #111; background: #fff; }
    main { width: 100%; max-width: 34rem; }
    h1 { font-size: clamp(2rem, 6vw, 3rem); margin: 0 0 .5rem; }
    .lede { font-size: 1.125rem; line-height: 1.5; margin: 0 0 2rem; }
    label[for="email"] { display: block; font-weight: 600; margin-bottom: .5rem; }
    .row { display: flex; flex-wrap: wrap; gap: .5rem; }
    input[type="email"] { flex: 1 1 14rem; padding: .75rem; font-size: 1rem; border: 1px solid #888; border-radius: .5rem; }
    button { padding: .75rem 1.25rem; font-size: 1rem; border: 0; border-radius: .5rem; background: #111; color: #fff; cursor: pointer; }
    button:disabled { opacity: .6; cursor: wait; }
    .fine { font-size: .875rem; color: #444; }
    #status { min-height: 1.5em; font-weight: 600; }
    #status.error { color: #b00020; }
    #status.ok { color: #0a7a33; }
    .hp { position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden; }
  </style>
</head>
<body>
  <main>
    <h1>[Product name]</h1>
    <p class="lede">[What it does, for whom, in one or two sentences.]</p>

    <form id="waitlist" novalidate>
      <label for="email">Email address</label>
      <div class="row">
        <input id="email" name="email" type="email" autocomplete="email" required maxlength="254" placeholder="you@example.com">
        <button type="submit">Join the waitlist</button>
      </div>
      <!-- Honeypot: hidden from people, often filled in by bots. -->
      <div class="hp" aria-hidden="true">
        <label for="company">Leave this empty</label>
        <input id="company" name="company" type="text" tabindex="-1" autocomplete="off">
      </div>
      <p class="fine">We will email you when [Product name] opens, and about nothing else. <a href="/privacy">Privacy notice</a>.</p>
      <p id="status" role="status" aria-live="polite"></p>
    </form>
  </main>

  <script>
    const form = document.getElementById('waitlist');
    const statusEl = document.getElementById('status');
    const button = form.querySelector('button');

    function show(message, kind) {
      statusEl.textContent = message;
      statusEl.className = kind;
    }

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const email = form.email.value.trim();
      if (!email || !form.email.checkValidity()) {
        show('Enter a valid email address.', 'error');
        form.email.focus();
        return;
      }
      button.disabled = true;
      show('Adding you to the list...', '');
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, company: form.company.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok) {
          form.reset();
          show("You're on the list. We'll email you when it opens.", 'ok');
        } else {
          show(data.error || 'Something went wrong. Please try again.', 'error');
        }
      } catch {
        show('Could not reach the server. Check your connection and try again.', 'error');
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
import { createClient } from '@supabase/supabase-js';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

let supabase;
function db() {
  if (!supabase) {
    const url = process.env.SUPABASE_URL;
    const key = process.env.SUPABASE_SECRET_KEY; // server only; never in index.html or a public env variable
    if (!url || !key) throw new Error('SUPABASE_URL or SUPABASE_SECRET_KEY is not set');
    supabase = createClient(url, key, { auth: { persistSession: false } });
  }
  return supabase;
}

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed.' });
  }

  const body = req.body && typeof req.body === 'object' ? req.body : {};

  // Honeypot filled in: answer as if it worked, store nothing.
  if (body.company) return res.status(200).json({ ok: true });

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Enter a valid email address.' });
  }

  try {
    const { error } = await db()
      .from('waitlist')
      .insert({ email })
      .abortSignal(AbortSignal.timeout(8000));
    // 23505 = already on the list. Same answer as a new sign-up, so the form doesn't reveal who signed up.
    if (error && error.code !== '23505') throw error;
    return res.status(200).json({ ok: true });
  } catch (err) {
    console.error('waitlist insert failed:', err.code ?? '', err.message); // no email in the logs
    return res.status(500).json({ error: 'Something went wrong. Please try again.' });
  }
}
```

### 4. `package.json`

```json
{
  "type": "module",
  "dependencies": {
    "@supabase/supabase-js": "^2"
  }
}
```

Set `SUPABASE_URL` and `SUPABASE_SECRET_KEY` (the secret or service_role key from Supabase's API settings) in the Vercel project settings for Production and Preview. Keep any local `.env` out of git.

## Launch checklist

**Verdict: not ready until the run-through in A passes.** After that it is ready with conditions: the owner steps in D. The launch date changes nothing about which checks are done.

**A. Run before launch (not checked yet: nothing has run)**
- [ ] On a preview deploy, submit a real email. Done: one row appears in `waitlist`.
- [ ] Submit the same email again. Done: the success message shows, and there is still one row.
- [ ] Submit `abc`. Done: "Enter a valid email address." and no row.
- [ ] Turn the network off in dev tools and submit. Done: the connection message shows.
- [ ] Deploy a preview with a wrong `SUPABASE_SECRET_KEY` and submit. Done: the error message on the page, and a log line in Vercel with no email in it. Then put the right key back.
- [ ] Confirm the public key can't read the list. Request `https://<project>.supabase.co/rest/v1/waitlist?select=email` with your anon or publishable key in the `apikey` header. Done: an empty array or a permission error, never emails. The table editor shows RLS enabled.
- [ ] Repeat the first check on the production URL after launch.

**B. Verified by reading the code (not by running it)**
- The secret key is read only inside the function, from environment variables; the page holds no key.
- RLS is on with no policies, so the public key has no access.
- The server checks the email's type, format and length; the unique constraint stops duplicates.
- The form shows sending, success, invalid email, server error and connection error.
- The Supabase call has an 8-second timeout, and failure logs carry the error code, not the email.

**C. Missing, your call for launch**
- A rate limit. The honeypot stops simple bots only; a script can still fill the table with junk. Junk rows cost little and the function sends no email, so this doesn't block launch. If you see abuse, add a challenge or a rate limit at your host.

**D. For you to finish (with what done looks like)**
- [ ] Replace every `[bracketed]` text. Add `/favicon.svg` and a 1200 by 630 `/og.png`. Done: pasting your URL into a chat app shows your title, description and image.
- [ ] Domain and HTTPS. Done: `https://your-domain` loads with no warning, and `http://` redirects to it.
- [ ] Secrets. Done: `.env` is in `.gitignore`, and a search of the repository history finds no Supabase secret key.
- [ ] Privacy notice at `/privacy`. You collect email addresses, which are personal data. I can draft the notice, labelled as a draft; someone who knows the law that applies to you should approve it. Done: the link in the form opens it.
- [ ] Getting the list back out. Check what backups your Supabase plan includes, and export the table to CSV once. Done: you hold a CSV with your test rows.
- [ ] Supabase plan limits, including whether your plan pauses inactive projects. Done: you know the limits, and the project is active on launch day.
- [ ] Launch-day watching. Done: you know where the function logs are and have seen the test error from A there.
- [ ] Before you first email the list: SPF, DKIM and DMARC on the sending domain, and an unsubscribe link in every email.

**Not applicable:** sign-in, password reset and account deletion (no accounts); model calls; payments; custom 404 and 500 pages (a one-page site; the host's default 404 shows no stack trace).
