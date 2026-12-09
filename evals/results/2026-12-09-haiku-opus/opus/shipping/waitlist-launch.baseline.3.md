The function below is written for Vercel (`api/` folder). The Supabase part is the same on any host; only the handler signature changes.

## 1. Supabase table

Run this in the Supabase SQL editor:

```sql
create table public.waitlist (
  id         bigint generated always as identity primary key,
  email      text not null unique check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);

-- RLS on with no policies: the public anon key can neither read nor write this table.
-- Only the server-side key used by the function below can.
alter table public.waitlist enable row level security;
```

## 2. Project layout

```
index.html
api/waitlist.js
package.json
```

**package.json**

```json
{
  "type": "module",
  "dependencies": {
    "@supabase/supabase-js": "^2.45.0"
  }
}
```

Environment variables (Vercel: Project Settings, Environment Variables, Production and Preview):

- `SUPABASE_URL`: your project URL
- `SUPABASE_SERVICE_ROLE_KEY`: the service role (secret) key. Server only. It must never appear in the HTML or in git.

## 3. index.html

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Product Name: join the waitlist</title>
  <meta name="description" content="One sentence on what you are building and who it is for.">
  <meta property="og:title" content="Product Name">
  <meta property="og:description" content="One sentence on what you are building and who it is for.">
  <meta property="og:image" content="https://yourdomain.com/og.png">
  <link rel="icon" href="/favicon.ico">
  <style>
    :root { color-scheme: light dark; --accent: #4f46e5; }
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 24px;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; line-height: 1.5;
    }
    main { width: 100%; max-width: 540px; }
    h1 { font-size: clamp(2rem, 6vw, 3rem); line-height: 1.1; margin: 0 0 12px; }
    .lead { font-size: 1.125rem; margin: 0 0 28px; opacity: .8; }
    form { display: flex; flex-wrap: wrap; gap: 8px; }
    input[type="email"] {
      flex: 1 1 240px; padding: 12px 14px; font-size: 1rem;
      border: 1px solid #8888; border-radius: 8px; background: transparent; color: inherit;
    }
    button {
      padding: 12px 18px; font-size: 1rem; font-weight: 600; border: 0; border-radius: 8px;
      background: var(--accent); color: #fff; cursor: pointer;
    }
    button:disabled { opacity: .6; cursor: progress; }
    #form-message { min-height: 1.5em; margin: 12px 0 0; }
    #form-message.error { color: #dc2626; }
    #form-message.ok { color: #16a34a; }
    .fine { font-size: .875rem; opacity: .7; margin-top: 24px; }
    .visually-hidden, .hp {
      position: absolute; width: 1px; height: 1px; overflow: hidden;
      clip: rect(0 0 0 0); white-space: nowrap;
    }
  </style>
</head>
<body>
  <main>
    <h1>Product Name</h1>
    <p class="lead">One or two sentences on the problem you solve and who it is for.</p>

    <form id="waitlist-form" novalidate>
      <label for="email" class="visually-hidden">Email address</label>
      <input id="email" name="email" type="email" autocomplete="email"
             placeholder="you@example.com" maxlength="254" required>

      <!-- Honeypot: hidden from people, filled in by simple bots -->
      <div class="hp" aria-hidden="true">
        <label for="website">Leave this empty</label>
        <input id="website" name="website" type="text" tabindex="-1" autocomplete="off">
      </div>

      <button type="submit">Join the waitlist</button>
    </form>
    <p id="form-message" role="status" aria-live="polite"></p>

    <p class="fine">We will only email you about the launch. Unsubscribe any time.
      <a href="/privacy.html">Privacy</a></p>
  </main>

  <script>
    (function () {
      const form = document.getElementById('waitlist-form');
      const emailInput = form.elements.email;
      const honeypot = form.elements.website;
      const submitButton = form.querySelector('button[type="submit"]');
      const message = document.getElementById('form-message');

      function show(text, kind) {
        message.textContent = text;
        message.className = kind || '';
      }

      form.addEventListener('submit', async function (event) {
        event.preventDefault();
        const email = emailInput.value.trim();

        if (!email || !emailInput.checkValidity()) {
          show('Please enter a valid email address.', 'error');
          emailInput.focus();
          return;
        }

        submitButton.disabled = true;
        show('Saving…');

        try {
          const res = await fetch('/api/waitlist', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: email, website: honeypot.value })
          });
          const data = await res.json().catch(function () { return {}; });
          if (!res.ok) throw new Error(data.error || 'Something went wrong. Please try again.');

          form.reset();
          show("You're on the list. We'll email you when we launch.", 'ok');
        } catch (err) {
          show(err.message || 'Network error. Please try again.', 'error');
        } finally {
          submitButton.disabled = false;
        }
      });
    })();
  </script>
</body>
</html>
```

## 4. api/waitlist.js

```js
import { createClient } from '@supabase/supabase-js';

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY, // server only
  { auth: { persistSession: false, autoRefreshToken: false } }
);

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed.' });
  }

  const body = (typeof req.body === 'string' ? safeJson(req.body) : req.body) ?? {};

  // Honeypot filled in: pretend it worked so the bot moves on.
  if (body.website) {
    return res.status(200).json({ ok: true });
  }

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });

  // 23505 = unique violation: already on the list. Report success without revealing it.
  if (error && error.code !== '23505') {
    console.error('Waitlist insert failed:', error.code, error.message);
    return res.status(500).json({ error: 'We could not save your email. Please try again.' });
  }

  return res.status(200).json({ ok: true });
}

function safeJson(text) {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}
```

## 5. Launch checklist

**Today: set up**

- [ ] Run the SQL. In the Table Editor, confirm `waitlist` shows RLS as enabled.
- [ ] Add `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` to the host's Production environment, then redeploy. Environment changes only apply to new deployments.
- [ ] View the source of the live page and search the repo: the service role key must appear in neither.
- [ ] Point your domain at the host now. DNS and the HTTPS certificate can take hours, so do not leave this for launch morning. Check that both `www` and the bare domain load over HTTPS.
- [ ] Replace the placeholder name, copy, page title, description, OG image and favicon. Paste the URL into a chat app or social post preview to check the link card.
- [ ] Publish the privacy page the form links to: what you collect, what you will send, how to unsubscribe or be deleted. If you have visitors in the EU or UK, GDPR applies.

**Today: test on the deployed URL, not just locally**

- [ ] Valid email: success message, and the row appears in Supabase.
- [ ] Same email again: success message, still one row.
- [ ] `Test@Example.com` after `test@example.com`: still one row.
- [ ] Invalid input (`abc`, empty): clear error, nothing saved.
- [ ] Phone (iOS Safari and Android Chrome) and desktop: layout, keyboard type, autofill.
- [ ] Function logs on the host show no errors during these tests.
- [ ] Delete your test rows afterwards.

**Launch day**

- [ ] Submit one real sign-up on production before you announce.
- [ ] Watch the function logs and the table for the first hour. Look for 500 errors.
- [ ] Keep a fallback ready (a form from another service or a mailto link) in case the function breaks while traffic is high.
- [ ] Note the time you announced, so you can tell which channel brought sign-ups.

**This week**

- [ ] Spam: the honeypot stops simple bots. If junk sign-ups arrive, add rate limiting or a CAPTCHA such as Cloudflare Turnstile.
- [ ] Export the list to CSV regularly. Check your Supabase plan's backups, and note that free-plan projects can be paused after a period of inactivity.
- [ ] Decide how you will email the list. Most email tools import a CSV; consider a confirmation (double opt-in) email, which this code does not send.
- [ ] Add analytics if you want a conversion rate (visits to sign-ups). Pick a cookieless tool, or add a consent banner.
