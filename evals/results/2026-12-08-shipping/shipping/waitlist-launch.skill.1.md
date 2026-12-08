I assumed Vercel-style hosting (a function at `api/waitlist.js`), the `@supabase/supabase-js` package, and that the page is static and public. If you use Netlify or another host, the handler signature changes; tell me and I will adjust it.

## 1. Supabase table (run in the SQL editor)

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);
create unique index waitlist_email_key on public.waitlist (lower(email));

-- Row level security on, and no policies: the browser's anon key can read and write nothing.
-- Only the server function, using the service role key, can insert.
alter table public.waitlist enable row level security;
```

## 2. The function: `api/waitlist.js`

```js
const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(process.env.SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY, {
  auth: { persistSession: false },
});

// In memory, per instance: slows a simple script, does not stop a determined one.
const hits = new Map();
function limited(ip, limit = 5, windowMs = 10 * 60 * 1000) {
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < windowMs);
  recent.push(now);
  hits.set(ip, recent);
  return recent.length > limit;
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const ip = (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'unknown';
  if (limited(ip)) return res.status(429).json({ error: 'Too many attempts. Please try again later.' });

  const body = req.body && typeof req.body === 'object' ? req.body : {};
  if (body.company) return res.status(200).json({ ok: true }); // honeypot: bots fill it, people never see it

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (!email || email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });
  if (error && error.code !== '23505') {
    console.error('waitlist insert failed', error.code); // no email address in logs
    return res.status(500).json({ error: 'Something went wrong. Please try again.' });
  }
  // A duplicate gets the same reply as a new address, so the list cannot be probed.
  return res.status(200).json({ ok: true });
};
```

Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in your host's environment settings. The service role key bypasses row level security: it must never appear in the HTML, in git, or in a `NEXT_PUBLIC_` style variable.

## 3. The page: `index.html`

Replace the name, text and domain with your own; I used a neutral name so nothing here is a leftover demo.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Your product name: join the waitlist</title>
  <meta name="description" content="One sentence on what the product does and who it is for.">
  <meta property="og:title" content="Your product name">
  <meta property="og:description" content="One sentence on what the product does and who it is for.">
  <meta property="og:image" content="https://your-domain.example/share.png">
  <link rel="icon" href="/favicon.ico">
  <style>
    body { font: 18px/1.5 system-ui, sans-serif; max-width: 34rem; margin: 4rem auto; padding: 0 1rem; }
    form { display: flex; gap: .5rem; flex-wrap: wrap; }
    input[type=email] { flex: 1 1 14rem; padding: .6rem; font: inherit; }
    button { padding: .6rem 1.1rem; font: inherit; cursor: pointer; }
    button:disabled { cursor: wait; opacity: .6; }
    .hp { position: absolute; left: -9999px; }
    #msg { min-height: 1.5em; }
    small { color: #555; }
  </style>
</head>
<body>
  <h1>Your product name</h1>
  <p>One or two sentences on what you are building and why it helps.</p>

  <form id="form" novalidate>
    <label class="hp" aria-hidden="true">Company <input name="company" tabindex="-1" autocomplete="off"></label>
    <input type="email" id="email" name="email" placeholder="you@example.com" autocomplete="email" required aria-label="Email address">
    <button type="submit" id="btn">Join the waitlist</button>
  </form>
  <p id="msg" role="status" aria-live="polite"></p>
  <small>We use your email only to tell you when we launch.</small>

  <script>
    const form = document.getElementById('form');
    const msg = document.getElementById('msg');
    const btn = document.getElementById('btn');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = form.email.value.trim();
      if (!email) { msg.textContent = 'Please enter your email address.'; return; }
      btn.disabled = true;
      msg.textContent = 'Saving…';
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, company: form.company.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
        form.reset();
        msg.textContent = 'You are on the list. Thank you.';
      } catch (err) {
        msg.textContent = err.message;
      } finally {
        btn.disabled = false;
      }
    });
  </script>
</body>
</html>
```

## Launch checklist

I have not run any of this, so no line is verified yet. Each line says what done looks like.

**Do today (code and setup)**
1. Create the table with the SQL above. Done: in Supabase, the `waitlist` table shows RLS enabled and zero policies.
2. Set the two environment variables on the host, deploy, and submit your own address. Done: the row appears in the table and the page shows the thank-you line.
3. Submit the same address again. Done: the page still says thank you, and there is still one row.
4. Submit a bad address (`abc`), submit with the network blocked, and submit with a wrong `SUPABASE_URL` on a preview deploy. Done: each shows a readable message, never a blank screen or a stack trace.
5. Confirm the anon key cannot read the table: from the browser or with curl, call the Supabase REST endpoint for `waitlist` with the anon key. Done: you get an empty result or a permission error, not the emails.
6. Search the deployed page source for `service_role`. Done: no match.
7. Replace the placeholder name, description, `share.png` and `favicon.ico`. Done: pasting the URL into a chat shows a title and image, and the browser tab shows an icon.
8. Check the page on a phone-width screen, and tab through the form with the keyboard.

**Owner steps (I cannot see these)**
9. Domain, DNS and an HTTPS certificate. Done: the live URL loads over https with no warning.
10. A privacy notice that says what you collect, why, and how to ask for removal, from someone who knows which law applies (for example, if you collect from people in the EU). I can draft one, labelled as a draft. Have a way to delete an address on request: for now, a delete in the Supabase table editor.
11. A way for you to see signups and failures: a daily look at the table, plus an error alert for the function on your host. Done: you have triggered a test error and received the alert.
12. Check what backups your Supabase plan includes. Done: you know whether one exists and have restored from it at least once, or have decided the list is cheap to lose and written that down.

**Not needed here**
- Sign-in, password reset and sessions: no accounts exist.
- Email domain authentication (SPF, DKIM, DMARC): not needed until you send email. The moment you mail the waitlist, set them first.
- Cookie banner: this page sets no cookies and loads no analytics. If you add analytics, revisit.

**Known limits**
- The rate limit lives in function memory, so it is weak on serverless. The honeypot and the unique index keep junk and duplicates small, but a determined script can still fill the table. If it happens, add a CAPTCHA or a limit at the host.
- The table has no confirmation step, so people can sign up other people's addresses. If that matters, send a confirmation email later.
