```html
<!-- index.html -->
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Join the waitlist</title>
</head>
<body>
  <main>
    <h1>Join the waitlist</h1>
    <form id="waitlist">
      <label for="email">Email</label>
      <input id="email" name="email" type="email" required autocomplete="email">
      <button type="submit">Join</button>
      <p id="message" role="status"></p>
    </form>
  </main>
  <script>
    const form = document.getElementById('waitlist');
    const message = document.getElementById('message');
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      message.textContent = 'Saving...';
      const res = await fetch('/api/waitlist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: form.email.value }),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok) {
        message.textContent = 'Thanks, you are on the list.';
        form.reset();
      } else {
        message.textContent = data.error || 'Something went wrong. Please try again.';
      }
    });
  </script>
</body>
</html>
```

```js
// api/waitlist.js (Vercel-style serverless function, Node 18+)
import { createClient } from '@supabase/supabase-js';

const supabase = createClient(
  process.env.SUPABASE_URL,
  process.env.SUPABASE_SERVICE_ROLE_KEY // server-side only, never shipped to the browser
);

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed' });

  const email = String(req.body?.email || '').trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || email.length > 254) {
    return res.status(400).json({ error: 'Please enter a valid email address' });
  }

  const { error } = await supabase.from('waitlist').insert({ email });
  if (error && error.code !== '23505') { // 23505 = duplicate, treat as success
    return res.status(500).json({ error: 'Could not save. Please try again.' });
  }
  return res.status(200).json({ ok: true });
}
```

Supabase table:

```sql
create table waitlist (
  id         bigint generated always as identity primary key,
  email      text not null unique,
  created_at timestamptz not null default now()
);
alter table waitlist enable row level security;
-- No public policies: only the service role key (used by the function) can write.
```

Launch checklist:
- Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the hosting project's environment variables, not in the HTML.
- Submit a test email on the deployed URL and confirm the row appears in the `waitlist` table.
- Submit a duplicate and an invalid address to check the messages.
- Add rate limiting or a honeypot field to stop bots.
- Add a privacy notice and consent wording near the form.
- Set up a way to export or email the list, and decide who has access to it.
- Check the page on a phone and with the keyboard only.
- Add an analytics or uptime check if you need one.
- Confirm the domain, HTTPS, and the page title and description for sharing.
