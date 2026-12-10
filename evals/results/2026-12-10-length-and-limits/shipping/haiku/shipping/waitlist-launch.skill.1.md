```html
<!-- index.html -->
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the waitlist</title>
  <meta name="description" content="Leave your email to hear when we launch.">
  <link rel="icon" href="/favicon.ico">
  <style>
    body { font-family: system-ui, sans-serif; max-width: 28rem; margin: 4rem auto; padding: 0 1rem; }
    input, button { font: inherit; padding: 0.6rem; width: 100%; box-sizing: border-box; }
    button { margin-top: 0.75rem; }
    #status { min-height: 1.5rem; }
  </style>
</head>
<body>
  <main>
    <h1>Be first to know when we launch</h1>
    <p>Leave your email and we will tell you when it opens.</p>

    <form id="waitlist" novalidate>
      <label for="email">Email address</label>
      <input id="email" name="email" type="email" required maxlength="254" autocomplete="email">

      <!-- Honeypot: hidden from people, often filled in by bots. -->
      <input name="website" type="text" tabindex="-1" autocomplete="off" aria-hidden="true"
             style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0;">

      <button type="submit">Join the waitlist</button>
      <p id="status" role="status" aria-live="polite"></p>
    </form>
  </main>

  <script>
    const form = document.getElementById('waitlist');
    const status = document.getElementById('status');
    const button = form.querySelector('button');

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const email = document.getElementById('email').value.trim();
      if (!email) {
        status.textContent = 'Enter your email address.';
        return;
      }

      button.disabled = true;
      status.textContent = 'Saving...';
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, website: form.website.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          status.textContent = data.error || 'Something went wrong. Please try again.';
        } else {
          form.reset();
          status.textContent = "You're on the list. We'll be in touch.";
        }
      } catch {
        status.textContent = 'Could not reach the server. Please try again.';
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

```js
// api/waitlist.js  (Vercel serverless function)
const { createClient } = require('@supabase/supabase-js');

// Server-only: the service role key must never reach the page or the repository.
const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY,
  { auth: { persistSession: false } }
);

const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,255}\.[^\s@]{2,24}$/;
const UNIQUE_VIOLATION = '23505';

module.exports = async (req, res) => {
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
  body = body || {};

  // Honeypot filled in: pretend success, store nothing.
  if (body.website) return res.status(200).json({ ok: true });

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Enter a valid email address' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });

  // A duplicate counts as success, so the form does not reveal who is already on the list.
  if (error && error.code !== UNIQUE_VIOLATION) {
    console.error('waitlist insert failed', error.code);
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }
  return res.status(200).json({ ok: true });
};
```

Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the Vercel project's environment variables. Install with `npm install @supabase/supabase-js`.

```sql
-- Run in the Supabase SQL editor.
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique check (char_length(email) between 3 and 254),
  created_at timestamptz not null default now()
);

alter table public.waitlist enable row level security;
-- No policies: the anon and authenticated roles cannot read or write.
-- The function uses the service role key, which bypasses row level security.
```

Launch checklist

Verified by me: nothing. I did not run the page, the function or the SQL.

Before launch, you must do:

1. Test the form end to end. Submit a valid email, an invalid one, the same email twice, and a filled honeypot. Then check the rows in the table. Done when each gives the result above.
2. Set the two environment variables in Vercel. Done when a deployed submit saves a row. Confirm the service role key appears in no file in the repository and no page source.
3. Add a rate limit or firewall rule to `/api/waitlist`. Nothing limits it now, so bots can fill the table. Done when a burst of requests from one address is refused.
4. Add a favicon file and a share image. The page links a favicon that is not in this code. Add an `og:image` tag as well. Done when both load.
5. Replace the placeholder copy with your real wording, and check the title and description.
6. Privacy notice. You collect emails, so a privacy notice is needed. Draft only: "DRAFT, needs review by someone who knows which law applies."
7. Decide who reads the list and how you export it. Test one export. Done when a CSV opens with every row.
8. Backups. Confirm your Supabase plan includes backups, and restore the table once to a scratch project. Done when the restore is recorded.
9. Uptime monitoring and error alerts go to an inbox you read. Done when a test alert arrives.
10. Check the page on a phone and with a keyboard only. Done when the form can be completed without a mouse.

Not checked: the live DNS, HTTPS, email sending, and any error page.
