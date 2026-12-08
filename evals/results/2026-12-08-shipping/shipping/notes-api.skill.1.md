I assumed a JSON API with no front end, email and password sign-in, and bearer tokens that expire after an hour. Install with `npm i express pg bcryptjs jsonwebtoken express-rate-limit`.

```js
'use strict';
/*
Run this SQL once:

create table users (
  id bigserial primary key,
  email text not null unique,
  password_hash text not null,
  created_at timestamptz not null default now()
);
create table notes (
  id bigserial primary key,
  user_id bigint not null references users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 200),
  body text not null default '' check (char_length(body) <= 10000),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index notes_user_idx on notes (user_id, updated_at desc);
*/
const express = require('express');
const { Pool } = require('pg');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const rateLimit = require('express-rate-limit');

const { DATABASE_URL, JWT_SECRET } = process.env;
const PORT = Number(process.env.PORT) || 3000;
if (!DATABASE_URL || !JWT_SECRET || JWT_SECRET.length < 32) {
  console.error('DATABASE_URL and a JWT_SECRET of at least 32 characters are required');
  process.exit(1);
}

const pool = new Pool({ connectionString: DATABASE_URL, connectionTimeoutMillis: 5000 });
const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '50kb' }));

const authLimiter = rateLimit({ windowMs: 15 * 60 * 1000, limit: 10, standardHeaders: true, legacyHeaders: false });
const apiLimiter = rateLimit({ windowMs: 60 * 1000, limit: 120, standardHeaders: true, legacyHeaders: false });

const DUMMY_HASH = bcrypt.hashSync('not-a-real-password', 12); // keeps login timing equal for unknown emails
const isEmail = (s) => typeof s === 'string' && s.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s);
const isId = (s) => /^\d{1,18}$/.test(s);
const signToken = (id) => jwt.sign({ sub: String(id) }, JWT_SECRET, { algorithm: 'HS256', expiresIn: '1h' });

function readCredentials(req) {
  const email = String(req.body?.email ?? '').trim().toLowerCase();
  const password = req.body?.password;
  const ok = isEmail(email) && typeof password === 'string' && password.length >= 10 && Buffer.byteLength(password) <= 72;
  return ok ? { email, password } : null;
}

function readNote(body) {
  const title = typeof body?.title === 'string' ? body.title.trim() : '';
  const text = body?.body === undefined ? '' : body.body;
  if (title.length < 1 || title.length > 200) return null;
  if (typeof text !== 'string' || text.length > 10000) return null;
  return { title, body: text };
}

function requireAuth(req, res, next) {
  const m = /^Bearer (.+)$/.exec(req.get('authorization') || '');
  if (!m) return res.status(401).json({ error: 'Sign in required' });
  try {
    req.userId = jwt.verify(m[1], JWT_SECRET, { algorithms: ['HS256'] }).sub;
    next();
  } catch {
    res.status(401).json({ error: 'Invalid or expired token' });
  }
}

app.get('/health', async (req, res) => {
  try { await pool.query('select 1'); res.json({ ok: true }); }
  catch { res.status(503).json({ ok: false }); }
});

app.post('/auth/register', authLimiter, async (req, res, next) => {
  try {
    const c = readCredentials(req);
    if (!c) return res.status(400).json({ error: 'A valid email and a password of at least 10 characters (72 bytes at most) are required' });
    const hash = await bcrypt.hash(c.password, 12);
    const { rows } = await pool.query(
      'insert into users (email, password_hash) values ($1, $2) returning id', [c.email, hash]);
    res.status(201).json({ token: signToken(rows[0].id) });
  } catch (err) {
    if (err.code === '23505') return res.status(409).json({ error: 'That email is already registered' });
    next(err);
  }
});

app.post('/auth/login', authLimiter, async (req, res, next) => {
  try {
    const c = readCredentials(req);
    if (!c) return res.status(400).json({ error: 'Email and password are required' });
    const { rows } = await pool.query('select id, password_hash from users where email = $1', [c.email]);
    const ok = await bcrypt.compare(c.password, rows[0]?.password_hash ?? DUMMY_HASH);
    if (!rows[0] || !ok) return res.status(401).json({ error: 'Wrong email or password' });
    res.json({ token: signToken(rows[0].id) });
  } catch (err) { next(err); }
});

app.use('/notes', apiLimiter, requireAuth);

app.get('/notes', async (req, res, next) => {
  try {
    const { rows } = await pool.query(
      `select id, title, body, created_at, updated_at from notes
       where user_id = $1 order by updated_at desc limit 100`, [req.userId]);
    res.json(rows);
  } catch (err) { next(err); }
});

app.post('/notes', async (req, res, next) => {
  try {
    const n = readNote(req.body);
    if (!n) return res.status(400).json({ error: 'title (1-200 characters) is required; body must be text of at most 10000 characters' });
    const { rows } = await pool.query(
      `insert into notes (user_id, title, body) values ($1, $2, $3)
       returning id, title, body, created_at, updated_at`, [req.userId, n.title, n.body]);
    res.status(201).json(rows[0]);
  } catch (err) { next(err); }
});

app.put('/notes/:id', async (req, res, next) => {
  try {
    if (!isId(req.params.id)) return res.status(404).json({ error: 'Not found' });
    const n = readNote(req.body);
    if (!n) return res.status(400).json({ error: 'title (1-200 characters) is required; body must be text of at most 10000 characters' });
    const { rows } = await pool.query(
      `update notes set title = $1, body = $2, updated_at = now()
       where id = $3 and user_id = $4
       returning id, title, body, created_at, updated_at`,
      [n.title, n.body, req.params.id, req.userId]);
    if (!rows[0]) return res.status(404).json({ error: 'Not found' });
    res.json(rows[0]);
  } catch (err) { next(err); }
});

app.delete('/notes/:id', async (req, res, next) => {
  try {
    if (!isId(req.params.id)) return res.status(404).json({ error: 'Not found' });
    const { rowCount } = await pool.query(
      'delete from notes where id = $1 and user_id = $2', [req.params.id, req.userId]);
    if (!rowCount) return res.status(404).json({ error: 'Not found' });
    res.status(204).end();
  } catch (err) { next(err); }
});

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request too large' });
  console.error('unhandled error', err.code || err.name); // no stack, no request data
  res.status(500).json({ error: 'Something went wrong' });
});

app.listen(PORT, () => console.log(`listening on ${PORT}`));
```

Every note query filters on `user_id` taken from the verified token, never from the request, so another user's note ID returns 404.

**Ready to deploy? No.**

- **Not checked:** I have not run this. I have not started the server, hit the database, or sent a request as one user for another user's note, so none of it is verified yet. Do that last test first: create two users and confirm user B gets 404 on user A's note.
- **Missing:** password reset, email verification, a sign-out that ends the session on the server (tokens just expire after an hour), and account deletion. If real people will sign up, they need reset and deletion before launch.
- **Missing:** tests, a migration tool (the SQL above is run by hand), and a 404 or 500 check against a real failure such as the database being down.
- **For you to finish:** set a strong `JWT_SECRET` on the host, serve only over HTTPS, put the app behind a proxy that sets `trust proxy` correctly so the rate limiter sees real IPs (the limiter counts in memory, so it resets on restart and is per instance), and run a database backup and a restore once.
