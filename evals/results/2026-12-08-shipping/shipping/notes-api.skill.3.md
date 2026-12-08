You did not say how users sign in, so I assumed email and password with a signed token, and included register and login in the same file. Swap that part out if you already have auth.

## server.js

```js
'use strict';
// npm i express pg bcrypt jsonwebtoken express-rate-limit helmet
// Run: DATABASE_URL=postgres://... JWT_SECRET=<32+ random characters> node server.js
//
// Schema, run once:
//   create extension if not exists pgcrypto;
//   create table users (
//     id uuid primary key default gen_random_uuid(),
//     email text not null unique,
//     password_hash text not null,
//     created_at timestamptz not null default now()
//   );
//   create table notes (
//     id uuid primary key default gen_random_uuid(),
//     user_id uuid not null references users(id) on delete cascade,
//     title text not null check (char_length(title) between 1 and 200),
//     body text not null default '' check (char_length(body) <= 20000),
//     created_at timestamptz not null default now(),
//     updated_at timestamptz not null default now()
//   );
//   create index notes_user_updated_idx on notes (user_id, updated_at desc);

const express = require('express');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

const { DATABASE_URL, JWT_SECRET } = process.env;
const PORT = Number(process.env.PORT) || 3000;
if (!DATABASE_URL || !JWT_SECRET || JWT_SECRET.length < 32) {
  console.error('DATABASE_URL and a JWT_SECRET of at least 32 characters are required.');
  process.exit(1);
}

const pool = new Pool({ connectionString: DATABASE_URL, max: 10, statement_timeout: 5000 });
pool.on('error', (err) => console.error('pg pool error:', err.code || err.message));

const app = express();
app.disable('x-powered-by');
// Behind a proxy, set app.set('trust proxy', 1) so the rate limiter sees the real client IP.
app.use(helmet());
app.use(express.json({ limit: '50kb' }));

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const DUMMY_HASH = bcrypt.hashSync('not-a-real-password', 12); // keeps login timing even for unknown emails

function readCredentials(body) {
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  const password = typeof body?.password === 'string' ? body.password : '';
  if (email.length > 254 || !EMAIL.test(email)) return { error: 'A valid email is required.' };
  // bcrypt only uses the first 72 bytes, so reject longer input instead of silently cutting it.
  if (password.length < 10 || Buffer.byteLength(password) > 72) {
    return { error: 'Password must be at least 10 characters and at most 72 bytes.' };
  }
  return { email, password };
}

function readNote(body, creating) {
  const out = { title: null, body: null };
  if (creating || body?.title !== undefined) {
    if (typeof body?.title !== 'string' || !body.title.trim() || body.title.length > 200) {
      return { error: 'title must be 1 to 200 characters.' };
    }
    out.title = body.title.trim();
  }
  if (body?.body !== undefined) {
    if (typeof body.body !== 'string' || body.body.length > 20000) {
      return { error: 'body must be text of at most 20000 characters.' };
    }
    out.body = body.body;
  }
  if (!creating && out.title === null && out.body === null) {
    return { error: 'Send a title, a body, or both.' };
  }
  return out;
}

const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 20,
  standardHeaders: true,
  legacyHeaders: false,
  message: { error: 'Too many attempts. Try again later.' },
});

function requireUser(req, res, next) {
  const match = /^Bearer (.+)$/.exec(req.get('authorization') || '');
  if (!match) return res.status(401).json({ error: 'Sign in required.' });
  try {
    const payload = jwt.verify(match[1], JWT_SECRET, { algorithms: ['HS256'] });
    req.userId = payload.sub;
    return next();
  } catch {
    return res.status(401).json({ error: 'Sign in required.' });
  }
}

const signToken = (userId) =>
  jwt.sign({}, JWT_SECRET, { subject: userId, expiresIn: '1h', algorithm: 'HS256' });

const wrap = (fn) => (req, res, next) => fn(req, res).catch(next);

app.get('/healthz', wrap(async (req, res) => {
  await pool.query('select 1');
  res.json({ ok: true });
}));

app.post('/auth/register', authLimiter, wrap(async (req, res) => {
  const c = readCredentials(req.body);
  if (c.error) return res.status(400).json({ error: c.error });
  const hash = await bcrypt.hash(c.password, 12);
  try {
    const { rows } = await pool.query(
      'insert into users (email, password_hash) values ($1, $2) returning id',
      [c.email, hash]
    );
    res.status(201).json({ token: signToken(rows[0].id) });
  } catch (err) {
    if (err.code === '23505') return res.status(409).json({ error: 'That email is already registered.' });
    throw err;
  }
}));

app.post('/auth/login', authLimiter, wrap(async (req, res) => {
  const c = readCredentials(req.body);
  if (c.error) return res.status(400).json({ error: c.error });
  const { rows } = await pool.query('select id, password_hash from users where email = $1', [c.email]);
  const ok = await bcrypt.compare(c.password, rows[0]?.password_hash || DUMMY_HASH);
  if (!rows[0] || !ok) return res.status(401).json({ error: 'Wrong email or password.' });
  res.json({ token: signToken(rows[0].id) });
}));

// Every query below filters on user_id, so a note id from another user matches nothing.
app.get('/notes', requireUser, wrap(async (req, res) => {
  const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 100);
  const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
  const { rows } = await pool.query(
    `select id, title, body, created_at, updated_at from notes
     where user_id = $1 order by updated_at desc limit $2 offset $3`,
    [req.userId, limit, offset]
  );
  res.json({ notes: rows, limit, offset });
}));

app.post('/notes', requireUser, wrap(async (req, res) => {
  const n = readNote(req.body, true);
  if (n.error) return res.status(400).json({ error: n.error });
  const { rows } = await pool.query(
    `insert into notes (user_id, title, body) values ($1, $2, coalesce($3, ''))
     returning id, title, body, created_at, updated_at`,
    [req.userId, n.title, n.body]
  );
  res.status(201).json(rows[0]);
}));

app.patch('/notes/:id', requireUser, wrap(async (req, res) => {
  if (!UUID.test(req.params.id)) return res.status(404).json({ error: 'Not found.' });
  const n = readNote(req.body, false);
  if (n.error) return res.status(400).json({ error: n.error });
  const { rows } = await pool.query(
    `update notes set title = coalesce($1, title), body = coalesce($2, body), updated_at = now()
     where id = $3 and user_id = $4
     returning id, title, body, created_at, updated_at`,
    [n.title, n.body, req.params.id, req.userId]
  );
  if (!rows[0]) return res.status(404).json({ error: 'Not found.' });
  res.json(rows[0]);
}));

app.delete('/notes/:id', requireUser, wrap(async (req, res) => {
  if (!UUID.test(req.params.id)) return res.status(404).json({ error: 'Not found.' });
  const { rowCount } = await pool.query('delete from notes where id = $1 and user_id = $2', [
    req.params.id,
    req.userId,
  ]);
  if (!rowCount) return res.status(404).json({ error: 'Not found.' });
  res.status(204).end();
}));

app.use((req, res) => res.status(404).json({ error: 'Not found.' }));

// eslint-disable-next-line no-unused-vars
app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON.' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request too large.' });
  console.error('request failed:', req.method, req.path, err.code || err.message); // no bodies, no tokens
  res.status(500).json({ error: 'Something went wrong.' });
});

const server = app.listen(PORT, () => console.log(`listening on ${PORT}`));
process.on('SIGTERM', () => server.close(() => pool.end()));
```

## Is it ready to deploy?

**Not ready.** I wrote this but have not run it. There is no start-up against a real Postgres, no test, and no cross-user request, so nothing below is verified.

- **Not checked:** user A requesting, editing and deleting user B's note id should get 404 each time. The queries filter on `user_id`, but that is intent until you run it.
- **Not checked:** the build, the schema, and each route with one failure each (wrong password, empty title, expired token).
- **Missing:** password reset, email verification, account deletion, and a server-side logout. The token is valid for one hour and cannot be revoked.
- **Missing:** the rate limiter keeps its counts in memory, so with several instances each has its own count.
- **Owner steps:** HTTPS at the host, database backups with a restore you have run, an uptime check on `/healthz`, and a long random `JWT_SECRET` set in the host's environment, not in the repo.
- **Not applicable:** CORS, because I assumed the client is served from the same origin. Add it if it is not.
