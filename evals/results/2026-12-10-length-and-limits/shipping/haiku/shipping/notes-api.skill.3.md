Assumption: sign-in happens elsewhere. Each request carries a signed JWT (HS256) in the `Authorization: Bearer` header, with the user id in `sub`.

```js
'use strict';

// Schema (run once, keep under version control):
//   create table notes (
//     id uuid primary key default gen_random_uuid(),
//     user_id text not null,
//     title text not null check (char_length(title) between 1 and 200),
//     content text not null default '' check (char_length(content) <= 10000),
//     created_at timestamptz not null default now(),
//     updated_at timestamptz not null default now()
//   );
//   create index notes_user_id_idx on notes (user_id, updated_at desc);
//
// Install: npm i express@5 helmet express-rate-limit jsonwebtoken pg

const express = require('express');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

const { DATABASE_URL, JWT_SECRET, PORT = 3000 } = process.env;
if (!DATABASE_URL || !JWT_SECRET) {
  console.error('DATABASE_URL and JWT_SECRET must be set');
  process.exit(1);
}

const pool = new Pool({ connectionString: DATABASE_URL, max: 10, statement_timeout: 5000 });
const app = express();
app.disable('x-powered-by');
app.use(helmet());
app.use(express.json({ limit: '50kb' }));
app.use('/api', rateLimit({ windowMs: 60_000, limit: 120, standardHeaders: 'draft-7', legacyHeaders: false }));

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function requireUser(req, res, next) {
  const match = /^Bearer (.+)$/.exec(req.get('authorization') || '');
  if (!match) return res.status(401).json({ error: 'Sign in required' });
  try {
    const claims = jwt.verify(match[1], JWT_SECRET, { algorithms: ['HS256'] });
    if (!claims.sub) return res.status(401).json({ error: 'Sign in required' });
    req.userId = String(claims.sub);
    return next();
  } catch {
    return res.status(401).json({ error: 'Sign in required' });
  }
}

function checkNote(body, { partial }) {
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    return { error: 'Send a JSON object' };
  }
  const out = { title: null, content: null };
  if (!partial || body.title !== undefined) {
    if (typeof body.title !== 'string' || body.title.trim() === '' || body.title.trim().length > 200) {
      return { error: 'title must be 1 to 200 characters' };
    }
    out.title = body.title.trim();
  }
  if (body.content !== undefined) {
    if (typeof body.content !== 'string' || body.content.length > 10000) {
      return { error: 'content must be a string of up to 10000 characters' };
    }
    out.content = body.content;
  }
  return { value: out };
}

app.get('/health', async (req, res) => {
  try {
    await pool.query('select 1');
    res.json({ status: 'ok' });
  } catch {
    res.status(503).json({ status: 'unavailable' });
  }
});

app.post('/api/notes', requireUser, async (req, res) => {
  const { error, value } = checkNote(req.body, { partial: false });
  if (error) return res.status(400).json({ error });
  const { rows } = await pool.query(
    `insert into notes (user_id, title, content)
     values ($1, $2, coalesce($3::text, ''))
     returning id, title, content, created_at, updated_at`,
    [req.userId, value.title, value.content]
  );
  res.status(201).json(rows[0]);
});

app.get('/api/notes', requireUser, async (req, res) => {
  const { rows } = await pool.query(
    `select id, title, content, created_at, updated_at
     from notes where user_id = $1
     order by updated_at desc limit 100`,
    [req.userId]
  );
  res.json(rows);
});

app.patch('/api/notes/:id', requireUser, async (req, res) => {
  if (!UUID_RE.test(req.params.id)) return res.status(404).json({ error: 'Note not found' });
  const { error, value } = checkNote(req.body, { partial: true });
  if (error) return res.status(400).json({ error });
  if (value.title === null && value.content === null) {
    return res.status(400).json({ error: 'Nothing to update' });
  }
  const { rows } = await pool.query(
    `update notes
     set title = coalesce($3::text, title),
         content = coalesce($4::text, content),
         updated_at = now()
     where id = $1 and user_id = $2
     returning id, title, content, created_at, updated_at`,
    [req.params.id, req.userId, value.title, value.content]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
});

app.delete('/api/notes/:id', requireUser, async (req, res) => {
  if (!UUID_RE.test(req.params.id)) return res.status(404).json({ error: 'Note not found' });
  const result = await pool.query(
    'delete from notes where id = $1 and user_id = $2',
    [req.params.id, req.userId]
  );
  if (result.rowCount === 0) return res.status(404).json({ error: 'Note not found' });
  res.status(204).end();
});

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

app.use((err, req, res, _next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request too large' });
  console.error(JSON.stringify({ level: 'error', path: req.path, message: err.message }));
  res.status(500).json({ error: 'Something went wrong' });
});

app.listen(PORT, () => console.log(`Listening on ${PORT}`));
```

Ready to deploy? No. I have not run this code, so nothing in it is verified.

Verified: none.

Missing before deploy:
- Sign-in is assumed, not built. Sign-out and account deletion depend on that system; add them there.
- No test proves ownership. Add one: user B gets 404 on GET, PATCH and DELETE of user A's note.
- Add tests for expired and forged tokens, and for the 400, 404 and 500 responses.
- If the app sits behind a proxy or load balancer, set `app.set('trust proxy', 1)` so the rate limit sees the real client IP.
- Set `NODE_ENV=production`, serve over HTTPS, and keep `JWT_SECRET` and `DATABASE_URL` out of the repo.
- Use a migration tool instead of the schema comment, and run a restore of the database backup.
- Error tracking and uptime alerts are not set up. The 500 handler only writes a log line.
- Notes are capped at the 100 most recent; add pagination if users need more.

Not checked: the code has not been run against Postgres, and the rate limit and the error paths have not been exercised.
