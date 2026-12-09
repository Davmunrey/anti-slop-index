**`index.html`**

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the waitlist</title>
  <meta name="description" content="Join the waitlist to get early access.">
  <style>
    body { font-family: system-ui, sans-serif; max-width: 28rem; margin: 4rem auto; padding: 0 1rem; line-height: 1.5; }
    form { display: grid; gap: 0.75rem; }
    input[type="email"] { padding: 0.6rem; font: inherit; }
    button { padding: 0.6rem; font: inherit; cursor: pointer; }
    button:disabled { cursor: wait; opacity: 0.6; }
    .hp { position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden; }
  </style>
</head>
<body>
  <main>
    <h1>Join the waitlist</h1>
    <p>Get early access when we launch. We use your email only for launch news.</p>

    <form id="waitlist-form">
      <label for="email">Email address</label>
      <input id="email" name="email" type="email" required maxlength="254" autocomplete="email">

      <!-- Honeypot: hidden from people, often filled in by bots. -->
      <div class="hp" aria-hidden="true">
        <label for="website">Leave this field empty</label>
        <input id="website" name="website" tabindex="-1" autocomplete="off">
      </div>

      <button type="submit">Join the waitlist</button>
      <p id="status" role="status" aria-live="polite"></p>
    </form>
  </main>

  <script>
    const form = document.getElementById('waitlist-form');
    const statusEl = document.getElementById('status');
    const button = form.querySelector('button');

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      statusEl.textContent = '';
      button.disabled = true;

      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email: form.email.value,
            website: form.website.value,
          }),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok) {
          form.reset();
          statusEl.textContent = "You're on the list. We'll be in touch.";
        } else {
          statusEl.textContent = data.error || 'Something went wrong. Please try again.';
        }
      } catch {
        statusEl.textContent = 'Network problem. Check your connection and try again.';
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

**`api/waitlist.js`** (Vercel-style serverless function; the same shape works on Netlify with small changes)

```javascript
// Environment, set in the hosting dashboard and never in the HTML:
//   SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
// Install: npm install @supabase/supabase-js
const { createClient } = require('@supabase/supabase-js');

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY,
  { auth: { persistSession: false } }
);

const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,255}\.[^\s@]{2,}$/;
const UNIQUE_VIOLATION = '23505'; // Postgres: the email is already on the list

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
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

  // A filled-in honeypot means a bot. Answer as if it worked and store nothing.
  if (body && body.website) {
    return res.status(200).json({ ok: true });
  }

  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Enter a valid email address.' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });
  // A duplicate counts as success, so the form does not reveal who is already listed.
  if (error && error.code !== UNIQUE_VIOLATION) {
    console.error('waitlist insert failed', error.code);
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }

  return res.status(200).json({ ok: true });
};
```

**Table: run in the Supabase SQL editor**

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique check (char_length(email) between 3 and 254),
  created_at timestamptz not null default now()
);

alter table public.waitlist enable row level security;
-- No policies. Browsers and anonymous clients cannot read or write this table.
-- The serverless function uses the service role key, which bypasses row level security.
```

**Launch checklist**

Verified by me: nothing. I have not run the page, the function or the database.

1. **Database.** Create the table above. Confirm RLS is on. Done when a request with the public anon key cannot read `waitlist`.
2. **Secrets.** Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the host's dashboard. Done when neither appears in the HTML, the repository or a browser's network response.
3. **Form tests on the live URL.** Submit a valid email, and confirm a row appears in `waitlist`. Submit an invalid email and expect the error message. Submit the same email twice and expect the same success message both times. Submit with the honeypot filled in (through the browser's developer tools) and confirm no row is written. Done when each result is seen.
4. **Failure test.** Set a wrong service key in a preview deploy and confirm the user sees the error message and no crash.
5. **Domain and HTTPS.** Point the domain at the host and confirm the certificate is valid. Owner step.
6. **Email.** Decide whether to send a confirmation email (double opt-in). Owner decision, and it depends on where your users live.
7. **Privacy.** Add a short notice on the page that says what the email is used for. A privacy policy is needed; a draft can be prepared and must be labelled as a draft, then reviewed by someone who knows the applicable law.
8. **Abuse.** Nothing limits how many emails one person can submit. Add a rate limit at the host, or accept the risk. Not built.
9. **Backups.** Check that Supabase backups are enabled for your plan, and run one restore before launch. Owner step.
10. **Monitoring.** Check where `console.error` output goes on your host, and who receives it. Set up an uptime alert for the page. Owner step.
11. **Page details.** Replace the page title and description with your product's, add a favicon, and add a share image.

**Ready to launch tomorrow?** Not until items 1 to 4 are done and seen. Items 5 to 10 are owner steps; each one must be done or accepted as a known gap.
