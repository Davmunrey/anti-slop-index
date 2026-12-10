Assumptions: the page is static and the function runs on Vercel (`api/waitlist.js`, Node 18 or newer). Dependency: `@supabase/supabase-js`. Environment variables, server only: `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`. The service role key never goes in the HTML.

**SQL, run once in Supabase**

```sql
create table public.waitlist (
  id         bigint generated always as identity primary key,
  email      text not null check (char_length(email) <= 254),
  created_at timestamptz not null default now()
);
create unique index waitlist_email_key on public.waitlist (lower(email));

-- No policies on purpose: the browser's public key can read and write nothing.
-- Only the function, using the service role key, can insert.
alter table public.waitlist enable row level security;
```

**`index.html`**

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>YOUR PRODUCT: join the waitlist</title>
  <meta name="description" content="REPLACE: one sentence on what the product does.">
  <meta property="og:title" content="YOUR PRODUCT">
  <meta property="og:description" content="REPLACE: one sentence on what the product does.">
  <meta property="og:image" content="https://YOURDOMAIN/share.png">
  <link rel="icon" href="/favicon.ico">
</head>
<body>
  <main>
    <h1>REPLACE: your headline</h1>
    <p>REPLACE: one line on who it is for.</p>
    <form id="form" novalidate>
      <label for="email">Email</label>
      <input id="email" name="email" type="email" autocomplete="email" required maxlength="254">
      <!-- Honeypot: people never see it. -->
      <input name="website" tabindex="-1" autocomplete="off" aria-hidden="true"
             style="position:absolute;left:-9999px">
      <button type="submit">Join the waitlist</button>
      <p id="msg" role="status" aria-live="polite"></p>
    </form>
    <p><small>We use your email only to tell you when we launch.
      <a href="/privacy.html">Privacy</a></small></p>
  </main>
  <script>
    const form = document.getElementById("form");
    const msg = document.getElementById("msg");
    const button = form.querySelector("button");

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = form.email.value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        msg.textContent = "Enter a valid email address.";
        return;
      }
      button.disabled = true;
      msg.textContent = "Saving...";
      try {
        const res = await fetch("/api/waitlist", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, website: form.website.value }),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok) {
          msg.textContent = "You are on the list. Thank you.";
          form.reset();
        } else {
          msg.textContent = data.error || "Something went wrong. Try again.";
        }
      } catch {
        msg.textContent = "Could not reach the server. Check your connection and try again.";
      } finally {
        button.disabled = false;
      }
    });
  </script>
</body>
</html>
```

**`api/waitlist.js`**

```js
const { createClient } = require("@supabase/supabase-js");

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY,
  { auth: { persistSession: false } }
);

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Per-instance only. See the checklist.
const hits = new Map();
function limited(ip) {
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < 60_000);
  recent.push(now);
  hits.set(ip, recent);
  return recent.length > 5;
}

module.exports = async (req, res) => {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return res.status(405).json({ error: "Method not allowed" });
  }

  const ip = (req.headers["x-forwarded-for"] || "").split(",")[0].trim() || "unknown";
  if (limited(ip)) return res.status(429).json({ error: "Too many requests. Try again in a minute." });

  const body = typeof req.body === "object" && req.body ? req.body : {};

  // A filled honeypot is a bot: answer as if it worked, save nothing.
  if (body.website) return res.status(200).json({ ok: true });

  const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
  if (!email || email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: "Enter a valid email address." });
  }

  const { error } = await supabase.from("waitlist").insert({ email });
  // 23505 is a duplicate. Answer the same as a new sign-up, so the form does not reveal who is on the list.
  if (error && error.code !== "23505") {
    console.error("waitlist insert failed", error.code);
    return res.status(500).json({ error: "Something went wrong. Try again." });
  }
  return res.status(200).json({ ok: true });
};
```

I have not run the page or the function, so none of it is verified.

**Launch checklist**

Do before launch, in the code:
- Replace every `REPLACE` and `YOUR` placeholder: title, description, headline, share image URL. Add a real `favicon.ico` and `share.png`. Done: view the page source and search for them.
- Write `privacy.html`. A draft is fine to start; someone who knows which law applies should review it before you collect real emails.
- Add a real 404 page, if your host's default is not acceptable to you.
- Rate limiting is per function instance and resets on a cold start, so it is weak. Use your host's firewall or a shared store if you expect abuse.

Run these tests (not done yet):
- Submit a valid email. Done: one row appears in `waitlist`.
- Submit the same email again, in another case. Done: the page says success and there is still one row.
- Submit an empty field, `a@b`, and a 300-character address. Done: each shows an error and nothing is saved.
- Turn off your network, then submit. Done: the page shows the connection message and the button works again.
- Set a wrong `SUPABASE_URL` in a preview deploy. Done: the page shows "Something went wrong" and no stack trace or key appears.
- Using the public anon key from your Supabase project, try `select` on `waitlist`. Done: it returns no rows or an error.
- Check on a phone and in two browsers.

Owner steps:
- Point the domain at the host and confirm HTTPS. Done: the browser shows a valid certificate on the apex and the `www` name.
- Confirm the service role key is set only as a server environment variable. Done: it does not appear in the page source or in the repository, and `.env` is in `.gitignore`.
- Turn on Supabase backups and send yourself an export of the table. Done: you opened the export.
- Add an uptime check on the page. Done: an alert reaches an address you read.
- If you will email the list, authenticate your sending domain with SPF, DKIM and DMARC first. Not needed on launch day if you will not send yet.

Not applicable: sign-in, password reset, payments, model calls.
