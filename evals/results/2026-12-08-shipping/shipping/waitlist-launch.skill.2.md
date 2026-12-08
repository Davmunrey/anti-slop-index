Assumptions: the site is on Vercel, which serves `index.html` and runs `api/waitlist.js` as a Node function. On Netlify the function's shape differs. The function uses your Supabase publishable (anon) key, not the service key, and the table allows inserts only, so a leaked environment variable cannot expose the list.

Install: `npm i @supabase/supabase-js`

## 1. Table: run in the Supabase SQL editor

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null,
  created_at timestamptz not null default now(),
  constraint waitlist_email_length check (char_length(email) between 3 and 254),
  constraint waitlist_email_shape check (email ~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$')
);

create unique index waitlist_email_key on public.waitlist (lower(email));

alter table public.waitlist enable row level security;

grant insert on public.waitlist to anon;

create policy "anyone can join the waitlist"
  on public.waitlist for insert to anon
  with check (true);
```

There is no select policy, so nobody can read the list through the API. You read it in the dashboard.

## 2. `index.html`

Text marked REPLACE is a placeholder. The checklist below lists it.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>REPLACE: Your Product, join the waitlist</title>
  <meta name="description" content="REPLACE: one sentence on what the product does.">
  <meta property="og:title" content="REPLACE: Your Product">
  <meta property="og:description" content="REPLACE: one sentence on what the product does.">
  <meta property="og:image" content="https://REPLACE-YOUR-DOMAIN/share.png">
  <link rel="icon" href="/favicon.ico">
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; color: #1a1a1a; }
    main { max-width: 36rem; margin: 0 auto; padding: 4rem 1.25rem; }
    h1 { font-size: 2rem; line-height: 1.2; }
    label { display: block; font-weight: 600; margin: 1.5rem 0 .25rem; }
    input[type=email] { width: 100%; box-sizing: border-box; padding: .75rem; font-size: 1rem; }
    button { margin-top: .75rem; padding: .75rem 1.25rem; font-size: 1rem; cursor: pointer; }
    button:disabled { opacity: .6; cursor: wait; }
    .hp { position: absolute; left: -9999px; }
    .note { font-size: .875rem; color: #555; }
  </style>
</head>
<body>
  <main>
    <h1>REPLACE: your headline</h1>
    <p>REPLACE: two sentences on who it is for and what changes for them.</p>

    <form id="waitlist" novalidate>
      <label for="email">Email address</label>
      <input id="email" name="email" type="email" autocomplete="email" maxlength="254" required>
      <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
      <button type="submit">Join the waitlist</button>
      <p id="status" role="status" aria-live="polite"></p>
      <p class="note">DRAFT notice: we use your email only to tell you when the product opens.
        We do not share it. To be removed, write to REPLACE@your-domain.</p>
    </form>
  </main>

  <script>
    const form = document.getElementById('waitlist');
    const statusEl = document.getElementById('status');
    const button = form.querySelector('button');

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const email = form.elements.email.value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        statusEl.textContent = 'Enter a valid email address.';
        return;
      }
      button.disabled = true;
      statusEl.textContent = 'Saving...';
      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, website: form.elements.website.value }),
        });
        if (res.ok) {
          form.reset();
          statusEl.textContent = 'You are on the list. Thank you.';
        } else {
          const data = await res.json().catch(() => ({}));
          statusEl.textContent = data.error || 'Something went wrong. Please try again.';
        }
      } catch {
        statusEl.textContent = 'Could not reach the server. Please try again.';
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

## 3. `api/waitlist.js`

Set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in your host's environment settings.

```js
const { createClient } = require('@supabase/supabase-js');

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
let client;

function db() {
  client ??= createClient(process.env.SUPABASE_URL, process.env.SUPABASE_PUBLISHABLE_KEY, {
    auth: { persistSession: false },
  });
  return client;
}

module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const body = req.body && typeof req.body === 'object' ? req.body : {};

  // Bots fill the hidden field. Pretend it worked and save nothing.
  if (typeof body.website === 'string' && body.website !== '') return res.status(200).json({ ok: true });

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL.test(email)) {
    return res.status(400).json({ error: 'Enter a valid email address.' });
  }

  if (!process.env.SUPABASE_URL || !process.env.SUPABASE_PUBLISHABLE_KEY) {
    console.error('waitlist: missing configuration');
    return res.status(500).json({ error: 'Could not save your email. Please try again later.' });
  }

  try {
    const { error } = await db().from('waitlist').insert({ email });
    // 23505 is a duplicate. Say success so the form does not reveal who is on the list.
    if (error && error.code !== '23505') {
      console.error('waitlist insert failed:', error.code);
      return res.status(500).json({ error: 'Could not save your email. Please try again.' });
    }
    return res.status(200).json({ ok: true });
  } catch {
    console.error('waitlist: request to Supabase failed');
    return res.status(500).json({ error: 'Could not save your email. Please try again.' });
  }
};
```

Logs never contain the email address.

## 4. Launch checklist

Nothing here has been run. I read the code; I did not deploy it.

**Verified by reading the code above**
- The browser calls only `/api/waitlist`. No Supabase key is in the HTML.
- The function checks the method, the email shape and length. The table checks them again and refuses duplicates without case.
- The page has states for idle, saving, success, invalid input and failure.
- The key in use can only insert, because RLS is on and the only policy is for insert.

**Not checked: do these before you tell anyone the URL**
1. Run the SQL. In the table editor, confirm RLS shows as enabled for `waitlist`.
2. Deploy with both environment variables set, submit a real address, and see the row in the dashboard.
3. Submit the same address again in capitals. Expect the success message and still one row.
4. Submit `not-an-email`, an empty box, and a 300-character address. Expect the error message each time. A GET to `/api/waitlist` must return 405.
5. Prove nobody can read the list: `curl "$SUPABASE_URL/rest/v1/waitlist?select=*" -H "apikey: $SUPABASE_PUBLISHABLE_KEY"` must return `[]` or a permission error.
6. Open the page on a phone width and look at the form with the keyboard open.

**Missing**
- Replace every REPLACE: title, description, headline, copy, share image URL, removal mailbox. Add a real `favicon.ico` and a `share.png`.
- A 404 page. Add `public/404.html` or the equivalent for your host.
- Flood protection. The honeypot stops simple bots only. Turn on your host's rate-limit or firewall rule for `/api/waitlist`, and watch the row count on launch day.
- Double opt-in. Addresses are not confirmed, so typos and addresses typed by someone else go on the list. Before you send anything to the list, send a confirmation message first, or you will mail people who did not ask.

**Steps for you as owner**
- DNS and certificate. Done looks like the apex and `www` both loading over HTTPS with no warning, one redirecting to the other.
- Environment variables set in the host, and no key in the repository. Done looks like `git log -p` showing no key.
- Export the list on a schedule you choose, and find out what backups your Supabase plan includes. A waitlist is small, but it is the only copy.
- An uptime alert on the page.
- A privacy policy page. You are collecting personal data, and which law applies depends on where you and your visitors are. The note on the form is a draft, not legal advice. Ask someone who knows the rules to review it and the policy.
- When you start sending mail: SPF, DKIM and DMARC on the sending domain.

**Not applicable:** sign-in, password reset, accounts, model calls and spending caps.

## Verdict

Not ready yet, because nothing has been run. Steps 1 to 5 take about ten minutes. When they pass and the placeholders are replaced, it is ready with conditions: the owner steps above.
