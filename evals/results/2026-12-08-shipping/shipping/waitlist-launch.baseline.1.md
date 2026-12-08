## 1. Supabase table

```sql
create table waitlist (
  id uuid primary key default gen_random_uuid(),
  email text not null unique,
  created_at timestamptz not null default now()
);

alter table waitlist enable row level security;
-- No policies: only the service role key (used by the function) can read or write.
```

## 2. Landing page

`index.html`

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the waitlist</title>
  <meta name="description" content="Be the first to know when we launch.">
  <style>
    body { font-family: system-ui, sans-serif; margin: 0; min-height: 100vh; display: grid; place-items: center; background: #f7f7f8; color: #111; }
    main { max-width: 480px; padding: 2rem; text-align: center; }
    h1 { font-size: 2rem; margin-bottom: .5rem; }
    form { display: flex; gap: .5rem; margin-top: 1.5rem; }
    input[type=email] { flex: 1; padding: .75rem; border: 1px solid #ccc; border-radius: 6px; font-size: 1rem; }
    button { padding: .75rem 1.25rem; border: 0; border-radius: 6px; background: #111; color: #fff; font-size: 1rem; cursor: pointer; }
    button:disabled { opacity: .6; cursor: default; }
    #message { margin-top: 1rem; min-height: 1.5rem; }
    .hp { position: absolute; left: -9999px; }
  </style>
</head>
<body>
  <main>
    <h1>Something new is coming</h1>
    <p>Leave your email and we will tell you the moment we launch.</p>
    <form id="form">
      <label for="email" class="hp">Email</label>
      <input type="email" id="email" name="email" placeholder="you@example.com" required autocomplete="email">
      <input type="text" name="website" class="hp" tabindex="-1" autocomplete="off">
      <button type="submit" id="btn">Join</button>
    </form>
    <p id="message" role="status"></p>
  </main>

  <script>
    const form = document.getElementById("form");
    const btn = document.getElementById("btn");
    const msg = document.getElementById("message");

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      btn.disabled = true;
      msg.textContent = "";
      try {
        const res = await fetch("/api/waitlist", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            email: form.email.value,
            website: form.website.value
          })
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || "Something went wrong. Please try again.");
        msg.textContent = "Thanks! You are on the list.";
        form.reset();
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

## 3. Serverless function

`api/waitlist.js` (works on Vercel; install with `npm install @supabase/supabase-js`)

```js
const { createClient } = require("@supabase/supabase-js");

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY
);

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

module.exports = async function handler(req, res) {
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return res.status(405).json({ error: "Method not allowed" });
  }

  const { email, website } = req.body || {};

  // Honeypot: bots fill this field, people do not.
  if (website) return res.status(200).json({ ok: true });

  const clean = typeof email === "string" ? email.trim().toLowerCase() : "";
  if (!clean || clean.length > 254 || !EMAIL_RE.test(clean)) {
    return res.status(400).json({ error: "Please enter a valid email address." });
  }

  const { error } = await supabase.from("waitlist").insert({ email: clean });

  if (error) {
    // 23505 = unique violation: already on the list. Treat as success.
    if (error.code === "23505") return res.status(200).json({ ok: true });
    console.error(error);
    return res.status(500).json({ error: "Could not save your email. Please try again." });
  }

  return res.status(201).json({ ok: true });
};
```

Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in your hosting environment variables. Never put the service role key in the HTML.

## Launch checklist

**Before you go live**
- [ ] Run the SQL in Supabase and confirm row level security is on.
- [ ] Add both environment variables to production and redeploy.
- [ ] Submit a real email on the live URL and confirm the row appears in Supabase.
- [ ] Submit the same email twice and confirm the user still sees a success message.
- [ ] Submit an invalid email and confirm the error shows.
- [ ] Check the page on a phone and in at least two browsers.
- [ ] Confirm the service role key is not in your repo or in any client-side file.

**Legal and trust**
- [ ] Add a short privacy line near the form saying what you do with the email.
- [ ] Add a way to be removed from the list (even if it is just a contact address).
- [ ] Add a cookie banner only if you add analytics or tracking.

**Page basics**
- [ ] Final title, description and a social preview image (Open Graph tags).
- [ ] Favicon.
- [ ] Custom domain with HTTPS working.
- [ ] Analytics or a simple visit counter, if you want one.

**Protection**
- [ ] Consider rate limiting the function (or add a CAPTCHA) if you expect bots.
- [ ] Turn on Supabase backups or export the table regularly.
- [ ] Set up an alert for function errors.

**Launch day**
- [ ] Have a plan for emailing the list (tool or export to CSV).
- [ ] Prepare the announcement posts and link to the page.
- [ ] Check the signup count a few hours after launch to confirm nothing is silently failing.
