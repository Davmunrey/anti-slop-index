Assumptions: sign-in happens elsewhere (your auth provider or another service) and sends each request a signed JWT as `Authorization: Bearer <token>`. This server only verifies that token and uses its `sub` claim as the user ID. Postgres is reachable through `DATABASE_URL`. Sign-in, sign-up and password reset are not part of this file.

Schema (run once):

```sql
create table notes (
  id         uuid primary key default gen_random_uuid(),
  user_id    text not null,
  title      text not null check (char_length(title) between 1 and 200),
  body       text not null default '' check (char_length(body) <= 20000),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index notes_user_created on notes (user_id, created_at desc);
```

`server.js` (`npm i express pg jsonwebtoken express-rate-limit`):

```js
'use strict';
const express = require('express');
const { Pool } = require('pg');
const jwt = require('jsonwebtoken');
const rateLimit = require('express-rate-limit');

const { DATABASE_URL, JWT_SECRET, PORT = 3000, TRUST_PROXY } = process.env;
if (!DATABASE_URL || !JWT_SECRET) {
  console.error('DATABASE_URL and JWT_SECRET are required');
  process.exit(1);
}

const pool = new Pool({
  connectionString: DATABASE_URL,
  max: 10,
  connectionTimeoutMillis: 5000,
  statement_timeout: 5000,
});

const app = express();
app.disable('x-powered-by');
if (TRUST_PROXY) app.set('trust proxy', Number(TRUST_PROXY));
app.use(express.json({ limit: '50kb' }));
app.use(rateLimit({ windowMs: 15 * 60 * 1000, limit: 300, standardHeaders: true, legacyHeaders: false }));

// Health check, before auth. Fails if the database is unreachable.
app.get('/healthz', async (_req, res) => {
  try {
    await pool.query('select 1');
    res.json({ ok: true });
  } catch {
    res.status(503).json({ ok: false });
  }
});

// Every route below needs a valid token. The user ID comes from the token only.
function requireUser(req, res, next) {
  const header = req.get('authorization') || '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : '';
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    if (typeof payload.sub !== 'string' || !payload.sub) throw new Error('no sub');
    req.userId = payload.sub;
    next();
  } catch {
    res.status(401).json({ error: 'Sign in required' });
  }
}
app.use('/notes', requireUser);

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

// Returns { value } or { error }. title and body are optional only when partial is true.
function parseNote(input, partial) {
  if (typeof input !== 'object' || input === null || Array.isArray(input)) {
    return { error: 'Body must be a JSON object' };
  }
  const out = {};
  if (input.title !== undefined) {
    if (typeof input.title !== 'string') return { error: 'title must be a string' };
    const title = input.title.trim();
    if (title.length < 1 || title.length > 200) return { error: 'title must be 1 to 200 characters' };
    out.title = title;
  } else if (!partial) {
    return { error: 'title is required' };
  }
  if (input.body !== undefined) {
    if (typeof input.body !== 'string') return { error: 'body must be a string' };
    if (input.body.length > 20000) return { error: 'body must be at most 20000 characters' };
    out.body = input.body;
  }
  if (partial && out.title === undefined && out.body === undefined) {
    return { error: 'Send title, body or both' };
  }
  return { value: out };
}

const wrap = (fn) => (req, res, next) => fn(req, res).catch(next);

app.get('/notes', wrap(async (req, res) => {
  const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 100);
  const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
  const { rows } = await pool.query(
    `select id, title, body, created_at, updated_at
       from notes where user_id = $1
      order by created_at desc, id limit $2 offset $3`,
    [req.userId, limit, offset]
  );
  res.json({ notes: rows, limit, offset });
}));

app.post('/notes', wrap(async (req, res) => {
  const { value, error } = parseNote(req.body, false);
  if (error) return res.status(400).json({ error });
  const { rows } = await pool.query(
    `insert into notes (user_id, title, body) values ($1, $2, $3)
     returning id, title, body, created_at, updated_at`,
    [req.userId, value.title, value.body ?? '']
  );
  res.status(201).json(rows[0]);
}));

app.put('/notes/:id', wrap(async (req, res) => {
  if (!UUID_RE.test(req.params.id)) return res.status(404).json({ error: 'Not found' });
  const { value, error } = parseNote(req.body, true);
  if (error) return res.status(400).json({ error });
  // The user_id condition is the ownership check. Someone else's note matches no row.
  const { rows } = await pool.query(
    `update notes
        set title = coalesce($3, title), body = coalesce($4, body), updated_at = now()
      where id = $1 and user_id = $2
      returning id, title, body, created_at, updated_at`,
    [req.params.id, req.userId, value.title ?? null, value.body ?? null]
  );
  if (!rows[0]) return res.status(404).json({ error: 'Not found' });
  res.json(rows[0]);
}));

app.delete('/notes/:id', wrap(async (req, res) => {
  if (!UUID_RE.test(req.params.id)) return res.status(404).json({ error: 'Not found' });
  const { rowCount } = await pool.query(
    'delete from notes where id = $1 and user_id = $2',
    [req.params.id, req.userId]
  );
  if (!rowCount) return res.status(404).json({ error: 'Not found' });
  res.status(204).end();
}));

app.use((_req, res) => res.status(404).json({ error: 'Not found' }));

// No stack traces to the client. The log gets the message only, never request bodies.
app.use((err, _req, res, _next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request too large' });
  console.error('unhandled error:', err.message);
  res.status(500).json({ error: 'Something went wrong' });
});

const server = app.listen(PORT, () => console.log(`listening on ${PORT}`));
process.on('SIGTERM', () => server.close(() => pool.end()));
```

Is it ready to deploy? No. I have not run it, so nothing below is verified.

- Verified: nothing. I wrote the code and did not run it, a test or a request.
- Missing: tests. At minimum, a request for user A's note with user B's token must return 404, and a request with no token must return 401. Add them before you deploy.
- Not checked: whether `JWT_SECRET` and the algorithm match what your sign-in service issues. If it signs with RS256 or uses a JWKS endpoint, the `jwt.verify` call must change. Also not checked: CORS (add it only if a browser on another origin calls this), and `TRUST_PROXY` (set it to the number of proxies in front of the app, or the rate limit sees only the proxy's address).
- Owner steps: TLS in front of the app, Postgres backups with one restore run, an uptime alert on `/healthz`, and a log destination someone watches.
- Not applicable: password reset, email verification and account deletion, because accounts live in your sign-in service. If that service does not delete a user's notes when an account is closed, add that.

It becomes ready with conditions once the two tests pass against a real Postgres and the owner steps are done.
