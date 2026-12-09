Assumptions: the page and the function deploy together on Vercel (`index.html` at the root, the function in `api/waitlist.js`). The function writes with the Supabase service role key, which stays on the server. There are no accounts and no emails are sent yet. Replace every `[bracketed]` text before launch.

Table, in the Supabase SQL editor:

```sql
create table public.waitlist (
  id bigint generated always as identity primary key,
  email text not null unique check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);

-- RLS on with no policies: the public anon key can neither read nor write this table.
-- The serverless function uses the service role key, which bypasses RLS.
alter table public.waitlist enable row level security;
revoke all on table public.waitlist from anon, authenticated;
```

`package.json`:

```json
{
  "type": "module",
  "dependencies": {
    "@supabase/supabase-js": "^2"
  }
}
```

`api/waitlist.js`:

```js
import { createClient } from '@supabase/supabase-js';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

let supabase;
function db() {
  if (!supabase) {
    const url = process.env.SUPABASE_URL;
    const key = process.env.SUPABASE_SERVICE_ROLE_KEY; // server only, never in the HTML
    if (!url || !key) throw new Error('SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY is not set');
    supabase = createClient(url, key, { auth: { persistSession: false, autoRefreshToken: false } });
  }
  return supabase;
}

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Use POST.' });
  }

  let body;
  try {
    body = req.body; // Vercel parses JSON here and throws on invalid JSON
  } catch {
    return res.status(400).json({ error: 'Send JSON.' });
  }
  if (!body || typeof body !== 'object') return res.status(400).json({ error: 'Send JSON.' });

  // Honeypot field. People never see it; simple bots fill it in. Answer as if it worked.
  if (typeof body.company === 'string' && body.company !== '') {
    return res.status(200).json({ ok: true });
  }

  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'Please enter a valid email address.' });
  }

  try {
    // A repeat sign-up is ignored and gets the same answer, so the form does not reveal who is on the list.
    const { error } = await db()
      .from('waitlist')
      .upsert({ email }, { onConflict: 'email', ignoreDuplicates: true });
    if (error) throw new Error(`Supabase error ${error.code}: ${error.message}`);
  } catch (err) {
    console.error('waitlist: save failed:', err.message); // no email address in the logs
    return res.status(500).json({ error: 'We could not save your email. Please try again in a minute.' });
  }

  return res.status(200).json({ ok: true });
}
```

`index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>[Product name]: [one-line promise]</title>
  <meta name="description" content="[One sentence on what it does and who it is for.]">
  <meta property="og:title" content="[Product name]">
  <meta property="og:description" content="[One sentence on what it does and who it is for.]">
  <meta property="og:image" content="https://[your-domain]/og.png">
  <meta property="og:url" content="https://[your-domain]/">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.ico" sizes="any">
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; color: #111; background: #fff; }
    main { max-width: 34rem; margin: 0 auto; padding: 18vh 1.5rem 4rem; }
    h1 { font-size: 2.25rem; margin: 0 0 0.75rem; }
    .lede { font-size: 1.15rem; line-height: 1.5; margin: 0 0 2rem; color: #333; }
    label { display: block; font-weight: 600; margin-bottom: 0.4rem; }
    .row { display: flex; gap: 0.5rem; flex-wrap: wrap; }
    input[type=email] { flex: 1 1 14rem; padding: 0.7rem; font-size: 1rem; border: 1px solid #999; border-radius: 6px; }
    button { padding: 0.7rem 1.1rem; font-size: 1rem; border: 0; border-radius: 6px; background: #111; color: #fff; cursor: pointer; }
    button:disabled { opacity: 0.6; cursor: default; }
    .hp { position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden; }
    #status { min-height: 1.5em; margin: 0.75rem 0 0; }
    #status.ok { color: #0a6b2d; }
    #status.error { color: #b00020; }
    .small { font-size: 0.85rem; color: #555; margin-top: 1.5rem; }
  </style>
</head>
<body>
  <main>
    <h1>[Product name]</h1>
    <p class="lede">[What it does and who it is for, in one or two sentences.]</p>

    <form id="waitlist">
      <label for="email">Email address</label>
      <div class="row">
        <input id="email" name="email" type="email" autocomplete="email" required maxlength="254"
               placeholder="you@example.com">
        <button type="submit">Join the waitlist</button>
      </div>
      <div class="hp" aria-hidden="true">
        <label for="company">Leave this empty</label>
        <input id="company" name="company" type="text" tabindex="-1" autocomplete="off">
      </div>
      <p id="status" role="status" aria-live="polite"></p>
    </form>

    <p class="small">
      We will use your email only to tell you when [Product name] launches.
      To be removed from the list, write to [contact address].
    </p>
  </main>

  <script type="module">
    const form = document.getElementById('waitlist');
    const emailInput = document.getElementById('email');
    const honeypot = document.getElementById('company');
    const button = form.querySelector('button');
    const statusEl = document.getElementById('status');

    function show(kind, message) {
      statusEl.className = kind;
      statusEl.textContent = message;
    }

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      button.disabled = true;
      show('', 'Adding you to the list...');

      try {
        const res = await fetch('/api/waitlist', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: emailInput.value.trim(), company: honeypot.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok) {
          form.reset();
          show('ok', "You're on the list. We'll email you when we launch.");
        } else {
          show('error', data.error || 'Something went wrong. Please try again.');
        }
      } catch {
        show('error', 'Could not reach the server. Check your connection and try again.');
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

## Launch checklist

Verdict today: not ready, only because nothing has been run and the placeholders are still in. I know of nothing in the code that blocks launch. Once steps 1 to 6 pass, it is ready with the owner's conditions in steps 7 to 11.

Before launch, in the project:

1. Replace every `[bracketed]` text in `index.html`. Done when a search of the file for `[` finds nothing.
2. Add `favicon.ico` and `og.png` (1200 by 630 pixels) at the site root. Done when both URLs load on the live domain and a link preview in a chat app shows the image.
3. Run the table SQL in Supabase. Done when the table exists and the Table Editor shows RLS enabled.
4. Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the host's production environment variables. Do not commit them, and keep any `.env` file in `.gitignore`. Done when "view source" on the live page shows no key, and `git log -p` shows none either.
5. Run each journey on the live URL, with failures:
   - A new email shows the success message, and one row appears in the table.
   - The same email again shows the same success message, and there is still one row.
   - `curl -X POST https://[your-domain]/api/waitlist -H 'Content-Type: application/json' -d '{"email":"not-an-email"}'` returns 400.
   - On a preview deploy with a wrong key, the form shows "We could not save your email", not a blank page or a stack trace.
6. Confirm the public key cannot read the list. `curl 'https://[project].supabase.co/rest/v1/waitlist?select=email' -H 'apikey: [anon key]'` must return an error or `[]`, never addresses.

Only you can finish:

7. Domain and HTTPS. Done when `https://[your-domain]` loads with a valid certificate and `http://` redirects to it.
8. A copy of the list you can restore. Check which backups your Supabase plan includes. Done when you have downloaded a CSV of the table once and opened it.
9. Seeing failures. Errors go to the host's function logs. Done when you know where those logs are and have read them once after the first real sign-ups.
10. Bot sign-ups. The honeypot stops simple bots, not a determined script. If your host offers a rate-limit rule, set one on `/api/waitlist` (for example 10 requests a minute per IP). Done when the rule is on, or you have decided to watch the table for junk on launch day.
11. Privacy text. The note under the form covers the basics. A full privacy policy needs someone who knows which law applies to you. I can write a draft, labelled as a draft. Done when the approved text is linked from the page.

Not applicable for tomorrow: sign-in limits, password reset and account flows (no accounts), model limits (no model calls), and email domain authentication (nothing is sent). That last one becomes applicable when you email the list at launch: set up SPF, DKIM and DMARC before that send.
