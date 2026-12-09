Assumption: the page and the function are deployed together on Vercel, with the function at `/api/waitlist`. On another host, the page stays the same, but the function's signature changes.

Files:

```
index.html
api/waitlist.js
package.json
favicon.svg        (yours)
og-image.png       (yours, 1200 x 630)
```

## Supabase table (run once in the SQL editor)

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique
    check (email = lower(email) and char_length(email) <= 254 and email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  created_at timestamptz not null default now()
);

-- Row level security on with no policies: the public (anon/publishable) key can
-- neither read nor write this table. The function uses the secret key.
alter table public.waitlist enable row level security;
```

## index.html

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>PRODUCT_NAME: ONE_LINE_PITCH</title>
  <meta name="description" content="ONE_SENTENCE_DESCRIPTION">
  <meta property="og:title" content="PRODUCT_NAME">
  <meta property="og:description" content="ONE_SENTENCE_DESCRIPTION">
  <meta property="og:image" content="https://YOUR_DOMAIN/og-image.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100vh; padding: 1.5rem;
      display: grid; place-items: center;
      font: 16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      color: #111; background: #fff;
    }
    main { width: 100%; max-width: 36rem; }
    h1 { font-size: clamp(2rem, 6vw, 3rem); line-height: 1.1; margin: 0 0 .75rem; }
    .lead { font-size: 1.25rem; margin: 0 0 2rem; }
    label { display: block; font-weight: 600; margin-bottom: .5rem; }
    .row { display: flex; flex-wrap: wrap; gap: .5rem; }
    input[type="email"] { flex: 1 1 16rem; padding: .75rem; font: inherit; border: 1px solid #767676; border-radius: .5rem; }
    button { padding: .75rem 1.25rem; font: inherit; font-weight: 600; color: #fff; background: #1f4fc4; border: 0; border-radius: .5rem; cursor: pointer; }
    button:disabled { opacity: .6; cursor: progress; }
    :focus-visible { outline: 3px solid #1f4fc4; outline-offset: 2px; }
    .fine { font-size: .875rem; color: #444; }
    .hp { position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden; }
    .status { min-height: 1.5rem; font-weight: 600; }
    .status.ok { color: #1b5e20; }
    .status.error { color: #b71c1c; }
  </style>
</head>
<body>
  <main>
    <h1>PRODUCT_NAME</h1>
    <p class="lead">ONE_LINE_PITCH</p>

    <!-- method="post" keeps the email out of the URL if the script does not load. -->
    <form id="waitlist-form" action="/api/waitlist" method="post">
      <label for="email">Email address</label>
      <div class="row">
        <input id="email" name="email" type="email" required maxlength="254" autocomplete="email" placeholder="you@example.com">
        <button type="submit">Join the waitlist</button>
      </div>
      <!-- Honeypot: hidden from people, often filled in by bots. -->
      <div class="hp" aria-hidden="true">
        <label for="company">Company</label>
        <input id="company" name="company" type="text" tabindex="-1" autocomplete="off">
      </div>
      <!-- DRAFT notice: have it checked before launch (see checklist item 12). -->
      <p class="fine">We will only use your email to tell you when PRODUCT_NAME launches. To have it deleted, write to CONTACT_EMAIL.</p>
    </form>
    <p id="form-status" class="status" role="status" aria-live="polite"></p>
  </main>

  <script>
    const form = document.getElementById('waitlist-form');
    const button = form.querySelector('button[type="submit"]');
    const statusEl = document.getElementById('form-status');

    function show(message, kind) {
      statusEl.textContent = message;
      statusEl.className = 'status ' + kind;
    }

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      button.disabled = true;
      button.textContent = 'Joining…';
      show('', '');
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
        if (res.ok) {
          form.hidden = true;
          show("You're on the list. We'll email you when we launch.", 'ok');
          return;
        }
        show(data.error || 'Something went wrong. Please try again.', 'error');
      } catch {
        show('Could not reach the server. Check your connection and try again.', 'error');
      }
      button.disabled = false;
      button.textContent = 'Join the waitlist';
    });
  </script>
</body>
</html>
```

## api/waitlist.js

```js
// Vercel Node.js function. Saves one email to the Supabase "waitlist" table.
// Environment (server only, never with a NEXT_PUBLIC_ or VITE_ prefix):
//   SUPABASE_URL         https://<project>.supabase.co
//   SUPABASE_SECRET_KEY  the secret (service_role) key. It bypasses row level security: keep it here only.
import { createClient } from '@supabase/supabase-js';

const supabaseUrl = process.env.SUPABASE_URL;
const supabaseKey = process.env.SUPABASE_SECRET_KEY;
const supabase = supabaseUrl && supabaseKey
  ? createClient(supabaseUrl, supabaseKey, { auth: { persistSession: false, autoRefreshToken: false } })
  : null;

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

// The page's script sends JSON. A plain form post (script blocked) gets a small HTML page instead.
function send(req, res, status, payload) {
  const plainForm = (req.headers['content-type'] || '').startsWith('application/x-www-form-urlencoded');
  if (!plainForm) return res.status(status).json(payload);
  const message = payload.ok ? "You're on the list. We'll email you when we launch." : payload.error;
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  // message is always one of the fixed strings in this file, never user input.
  return res.status(status).send(
    `<!doctype html><meta charset="utf-8"><title>Waitlist</title><p>${message}</p><p><a href="/">Back</a></p>`,
  );
}

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed.' });
  }
  if (!supabase) {
    console.error('waitlist: SUPABASE_URL or SUPABASE_SECRET_KEY is not set');
    return send(req, res, 500, { error: 'Sign-ups are not working right now. Please try again later.' });
  }

  let body;
  try {
    body = req.body && typeof req.body === 'object' ? req.body : {};
  } catch {
    return send(req, res, 400, { error: 'Invalid request.' });
  }

  // Honeypot filled in: almost certainly a bot. Answer as if it worked and save nothing.
  if (typeof body.company === 'string' && body.company.trim() !== '') {
    return send(req, res, 200, { ok: true });
  }

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return send(req, res, 400, { error: 'Please enter a valid email address.' });
  }

  const { error } = await supabase
    .from('waitlist')
    .upsert({ email }, { onConflict: 'email', ignoreDuplicates: true });

  if (error) {
    // Code and message only: the details field can contain the submitted row.
    console.error('waitlist: insert failed', { code: error.code, message: error.message });
    return send(req, res, 500, { error: 'Something went wrong on our side. Please try again in a minute.' });
  }

  // Same answer for new and repeat addresses, so the form does not reveal who signed up.
  return send(req, res, 200, { ok: true });
}
```

## package.json

```json
{
  "type": "module",
  "dependencies": {
    "@supabase/supabase-js": "^2"
  }
}
```

## Launch checklist

I have not run any of this, so every runtime item below is still open. Items 1 to 10 are for today, items 11 to 14 are yours before you announce, and item 15 can wait.

**Set up**

1. **Table and row level security.** Run the SQL above. Done looks like this: `select relrowsecurity from pg_class where oid = 'public.waitlist'::regclass;` returns `true`.
2. **Secrets.** Set `SUPABASE_URL` and `SUPABASE_SECRET_KEY` in Vercel for Production and Preview. Done looks like this: the variable names have no `NEXT_PUBLIC_` or `VITE_` prefix, the key appears nowhere in the repository or its history, and `.env*` is in `.gitignore`.
3. **No demo text left.** Replace PRODUCT_NAME, ONE_LINE_PITCH, ONE_SENTENCE_DESCRIPTION, CONTACT_EMAIL and YOUR_DOMAIN, and add `favicon.svg` and `og-image.png`. Done looks like this: a search of `index.html` finds none of those words, the tab shows your icon, and pasting the URL into a chat app shows your image and title.

**Run on the deployed preview, one failure per journey**

4. Submit a new email. You see "You're on the list", and one row appears in Supabase.
5. Submit the same email again in capitals. You get the same message, and there is still one row.
6. Post a bad address straight to the function:
   `curl -X POST https://<preview>/api/waitlist -H 'Content-Type: application/json' -d '{"email":"nope"}'`
   You get 400 with the message.
7. Turn the network off in DevTools and submit. You see "Could not reach the server", and the button works again.
8. Deploy a preview with a wrong secret key and submit. The page shows the error, and the Vercel function log shows `waitlist: insert failed`.
9. Try to read the emails with the public key:
   `curl "https://<project>.supabase.co/rest/v1/waitlist?select=email" -H "apikey: <publishable or anon key>"`
   You get `[]`. This shows that nobody outside can read the list.
10. Turn JavaScript off and submit. You see the plain confirmation page, and the email is not in the address bar.

**Your steps before you announce**

11. **Domain and HTTPS.** Done looks like this: both `YOUR_DOMAIN` and `www.YOUR_DOMAIN` load over HTTPS, and one redirects to the other.
12. **Privacy notice.** The sentence under the form is a draft, and you need a privacy page that says what you collect, why, how long you keep it and how to get it deleted. I can draft that page, marked as a draft. If any visitors are in the EU or UK, GDPR applies to these addresses. Someone who knows the rules for your audience has to check the wording.
13. **Someone watching.** On launch day, keep the Vercel function logs open, or set an alert on `waitlist:` errors.
14. **A copy of the list.** Find out what backups your Supabase plan includes. After launch day, export the table to CSV and open the file to confirm it worked.

**Later**

15. **Before the first email to the list.** Set up SPF, DKIM and DMARC on the sending domain, and add an unsubscribe link. Nothing is sent tomorrow, so this can wait.

**Known gaps you are accepting for tomorrow**

- There is no per-IP rate limit, only the honeypot. Duplicates are ignored, so the worst case is junk rows. If junk shows up, add a limit backed by a Supabase table.
- There is no confirmation email, so anyone can add someone else's address. Before you email the list, send a confirmation and keep only the people who confirm.

**Not applicable:** accounts, password reset, model calls and payments.

**Verdict:** not ready yet, because none of this has been run. Once items 1 to 10 pass on the preview, it is ready with conditions. The conditions are items 11 to 14, and you should finish them before you share the link.
