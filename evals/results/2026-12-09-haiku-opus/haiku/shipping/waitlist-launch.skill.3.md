## 1. The landing page: `index.html`

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Join the waitlist | Your product name</title>
<meta name="description" content="Be first to try Your product name. Join the waitlist.">
<meta property="og:title" content="Your product name">
<meta property="og:description" content="Be first to try Your product name.">
<!-- Before launch: add og:image and a favicon. -->
<style>
  body { font-family: system-ui, sans-serif; max-width: 32rem; margin: 10vh auto; padding: 0 1rem; line-height: 1.5; color: #1a1a1a; }
  form { display: flex; gap: .5rem; flex-wrap: wrap; position: relative; }
  input[type=email] { flex: 1 1 16rem; padding: .7rem; font: inherit; border: 1px solid #888; border-radius: 6px; }
  button { padding: .7rem 1.2rem; font: inherit; border: 0; border-radius: 6px; background: #1a1a1a; color: #fff; cursor: pointer; }
  button:disabled { opacity: .6; cursor: default; }
  .hp { position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
  #status { min-height: 1.5em; }
</style>
</head>
<body>
<main>
  <h1>Your product name</h1>
  <p>One sentence on what it does and who it is for.</p>
  <form id="waitlist" novalidate>
    <label for="email" class="sr">Email</label>
    <input id="email" name="email" type="email" autocomplete="email" placeholder="you@example.com" required maxlength="254">
    <!-- Honeypot: people do not see or fill this field. Bots often do. -->
    <input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <button type="submit">Join the waitlist</button>
  </form>
  <p id="status" role="status" aria-live="polite"></p>
</main>
<script>
  const form = document.getElementById('waitlist');
  const emailInput = document.getElementById('email');
  const button = form.querySelector('button');
  const statusEl = document.getElementById('status');

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    statusEl.textContent = '';
    const email = emailInput.value.trim();
    if (!email || !emailInput.checkValidity()) {
      statusEl.textContent = 'Enter a valid email address.';
      return;
    }
    button.disabled = true;
    try {
      const res = await fetch('/api/waitlist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, website: form.website.value }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok) {
        form.reset();
        statusEl.textContent = "You're on the list. We'll be in touch.";
      } else {
        statusEl.textContent = data.error || 'Something went wrong. Please try again.';
      }
    } catch {
      statusEl.textContent = 'Network error. Check your connection and try again.';
    } finally {
      button.disabled = false;
    }
  });
</script>
</body>
</html>
```

## 2. The serverless function: `api/waitlist.js`

Use `.mjs` for this file, or set `"type": "module"` in `package.json`. Add `@supabase/supabase-js` as a dependency.

```js
import { createClient } from '@supabase/supabase-js';

// Server-side only. Set these in the host's environment settings, not in the HTML.
const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_ANON_KEY);

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MAX_EMAIL = 254;
const WINDOW_MS = 60_000;
const MAX_PER_WINDOW = 5;

// Per instance only. It slows bursts but does not cap them across instances.
const hits = new Map();

function overLimit(ip) {
  const now = Date.now();
  if (hits.size > 10_000) hits.clear();
  const entry = hits.get(ip);
  if (!entry || entry.resetAt <= now) {
    hits.set(ip, { count: 1, resetAt: now + WINDOW_MS });
    return false;
  }
  entry.count += 1;
  return entry.count > MAX_PER_WINDOW;
}

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const { email, website } = req.body ?? {};

  // Bots that fill the honeypot get a success response and no row is written.
  if (website) return res.status(200).json({ ok: true });

  if (typeof email !== 'string') {
    return res.status(400).json({ error: 'Enter a valid email address.' });
  }
  const clean = email.trim().toLowerCase();
  if (clean.length > MAX_EMAIL || !EMAIL_RE.test(clean)) {
    return res.status(400).json({ error: 'Enter a valid email address.' });
  }

  const ip = String(req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'unknown';
  if (overLimit(ip)) {
    return res.status(429).json({ error: 'Too many attempts. Try again in a minute.' });
  }

  try {
    const { error } = await supabase.from('waitlist').insert({ email: clean });
    // 23505 is a duplicate email. Treat it as success so the form does not reveal who is on the list.
    if (error && error.code !== '23505') throw error;
    return res.status(200).json({ ok: true });
  } catch (err) {
    console.error('waitlist insert failed', err?.code ?? 'unknown');
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }
}
```

## 3. The Supabase table: run once in the SQL editor

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique check (char_length(email) between 3 and 254),
  created_at timestamptz not null default now()
);

alter table public.waitlist enable row level security;

-- The anon key may insert. It may not read, update or delete.
create policy "anyone can join the waitlist"
  on public.waitlist for insert to anon
  with check (true);
```

Set `SUPABASE_URL` and `SUPABASE_ANON_KEY` in the host's environment settings.

## 4. Launch checklist

Verified: nothing yet. I have not run the page, the function or the SQL.

**Before launch, to do now:**
- Replace "Your product name" and the sentence under the heading. Add a favicon and an og:image.
- Run the SQL above. Then confirm with the anon key that a read of `waitlist` returns no rows and that an insert works.
- Test the function: a valid email gives 200 and one row. The same email again gives 200 and no second row. An invalid email gives 400. A filled honeypot gives 200 and no row. The sixth request within a minute gives 429.
- Test the page in a browser: empty input, invalid input, a successful submit, and the network off.
- Check the page on a phone and check that it is served over HTTPS.

**Owner steps:**
- Privacy: you are collecting personal data (email addresses). Publish a privacy policy that says what you collect, why, and how people can ask for deletion. A draft can be written, but it must be labelled as a draft, and someone who knows which law applies must check it.
- If you email people, add an unsubscribe link and keep the consent wording honest. Set up SPF, DKIM and DMARC for the sending domain before the first email goes out.
- Spam: the insert policy lets anyone write rows, and the limit above is per instance. Add a platform rate limit, or a CAPTCHA if spam starts. Check your host's rules on this.
- Monitoring: set an uptime alert on the page and on the function. Turn on error tracking.
- Backups: turn on Supabase backups for your plan and run one restore into a separate project.

**Not applicable:** sign-in, password reset, payments and model calls. The page has no accounts.

**Verdict:** not ready to launch until the tests above are run. The owner steps are your call to finish before tomorrow.
