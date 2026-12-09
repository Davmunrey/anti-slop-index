**server.js**

```js
// Notes API: Express + Postgres in one file.
//
// Install:  npm install express@5 pg bcrypt jsonwebtoken helmet express-rate-limit
// Env:      DATABASE_URL   postgres://user:pass@host:5432/db
//           JWT_SECRET     at least 32 random characters
//           PORT           optional, default 3000
//           TRUST_PROXY    number of proxy hops (e.g. 1) when behind a load balancer
// Requires Postgres 13+ (gen_random_uuid is built in).
'use strict';

const express = require('express');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

const { DATABASE_URL, JWT_SECRET, PORT = 3000, TRUST_PROXY } = process.env;
if (!DATABASE_URL || !JWT_SECRET || JWT_SECRET.length < 32) {
  console.error('Set DATABASE_URL and JWT_SECRET (at least 32 characters).');
  process.exit(1);
}

const pool = new Pool({ connectionString: DATABASE_URL, max: 10 });

const SCHEMA = `
  CREATE TABLE IF NOT EXISTS users (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
  );
  CREATE TABLE IF NOT EXISTS notes (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      TEXT NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
    body       TEXT NOT NULL DEFAULT '' CHECK (char_length(body) <= 20000),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
  );
  CREATE INDEX IF NOT EXISTS notes_user_updated_idx ON notes (user_id, updated_at DESC);
`;

const BCRYPT_ROUNDS = 12;
const TOKEN_TTL = '1h';
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
// Compared against when the email is unknown, so login takes the same time either way.
const DUMMY_HASH = bcrypt.hashSync('no-such-user', BCRYPT_ROUNDS);

const app = express();
if (TRUST_PROXY) app.set('trust proxy', Number(TRUST_PROXY));
app.use(helmet());
app.use(express.json({ limit: '50kb' }));

// Express 5 already forwards rejected promises; the wrapper keeps this safe on Express 4 too.
const wrap = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

// ---------- helpers ----------

function issueToken(userId) {
  return jwt.sign({}, JWT_SECRET, { subject: userId, expiresIn: TOKEN_TTL, algorithm: 'HS256' });
}

function requireAuth(req, res, next) {
  const [scheme, token] = (req.get('authorization') || '').split(' ');
  if (scheme !== 'Bearer' || !token) {
    return res.status(401).json({ error: 'Missing bearer token' });
  }
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    req.userId = payload.sub;
    next();
  } catch {
    res.status(401).json({ error: 'Invalid or expired token' });
  }
}

function readCredentials(body) {
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  const password = typeof body?.password === 'string' ? body.password : '';
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return { error: 'A valid email is required' };
  }
  // bcrypt ignores everything after 72 bytes, so reject longer passwords instead of truncating silently.
  if (password.length < 8 || Buffer.byteLength(password, 'utf8') > 72) {
    return { error: 'Password must be at least 8 characters and at most 72 bytes' };
  }
  return { email, password };
}

function readNote(body, { partial }) {
  const { title, body: text } = body ?? {};
  const note = {};
  if (title !== undefined || !partial) {
    if (typeof title !== 'string' || !title.trim() || title.length > 200) {
      return { error: 'title must be 1 to 200 characters' };
    }
    note.title = title.trim();
  }
  if (text !== undefined) {
    if (typeof text !== 'string' || text.length > 20000) {
      return { error: 'body must be a string of at most 20000 characters' };
    }
    note.body = text;
  }
  if (partial && Object.keys(note).length === 0) {
    return { error: 'Send a title and/or body to update' };
  }
  return { note };
}

// ---------- auth routes ----------

const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 20,
  standardHeaders: 'draft-7',
  legacyHeaders: false,
});

app.post('/auth/register', authLimiter, wrap(async (req, res) => {
  const creds = readCredentials(req.body);
  if (creds.error) return res.status(400).json({ error: creds.error });

  const hash = await bcrypt.hash(creds.password, BCRYPT_ROUNDS);
  try {
    const { rows } = await pool.query(
      'INSERT INTO users (email, password_hash) VALUES ($1, $2) RETURNING id',
      [creds.email, hash]
    );
    res.status(201).json({ token: issueToken(rows[0].id) });
  } catch (err) {
    if (err.code === '23505') return res.status(409).json({ error: 'Email already registered' });
    throw err;
  }
}));

app.post('/auth/login', authLimiter, wrap(async (req, res) => {
  const creds = readCredentials(req.body);
  if (creds.error) return res.status(401).json({ error: 'Invalid email or password' });

  const { rows } = await pool.query(
    'SELECT id, password_hash FROM users WHERE email = $1',
    [creds.email]
  );
  const user = rows[0];
  const ok = await bcrypt.compare(creds.password, user ? user.password_hash : DUMMY_HASH);
  if (!user || !ok) return res.status(401).json({ error: 'Invalid email or password' });

  res.json({ token: issueToken(user.id) });
}));

// ---------- notes routes (every query is scoped to req.userId) ----------

const COLUMNS = 'id, title, body, created_at, updated_at';
const notes = express.Router();
notes.use(requireAuth);

notes.param('id', (req, res, next, id) => {
  if (!UUID_RE.test(id)) return res.status(404).json({ error: 'Note not found' });
  next();
});

notes.get('/', wrap(async (req, res) => {
  const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 100);
  const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
  const { rows } = await pool.query(
    `SELECT ${COLUMNS} FROM notes
      WHERE user_id = $1
      ORDER BY updated_at DESC
      LIMIT $2 OFFSET $3`,
    [req.userId, limit, offset]
  );
  res.json({ notes: rows, limit, offset });
}));

notes.post('/', wrap(async (req, res) => {
  const { note, error } = readNote(req.body, { partial: false });
  if (error) return res.status(400).json({ error });

  const { rows } = await pool.query(
    `INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING ${COLUMNS}`,
    [req.userId, note.title, note.body ?? '']
  );
  res.status(201).json(rows[0]);
}));

notes.get('/:id', wrap(async (req, res) => {
  const { rows } = await pool.query(
    `SELECT ${COLUMNS} FROM notes WHERE id = $1 AND user_id = $2`,
    [req.params.id, req.userId]
  );
  if (!rows.length) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
}));

notes.patch('/:id', wrap(async (req, res) => {
  const { note, error } = readNote(req.body, { partial: true });
  if (error) return res.status(400).json({ error });

  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($1, title),
            body = COALESCE($2, body),
            updated_at = now()
      WHERE id = $3 AND user_id = $4
      RETURNING ${COLUMNS}`,
    [note.title ?? null, note.body ?? null, req.params.id, req.userId]
  );
  if (!rows.length) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
}));

notes.delete('/:id', wrap(async (req, res) => {
  const { rowCount } = await pool.query(
    'DELETE FROM notes WHERE id = $1 AND user_id = $2',
    [req.params.id, req.userId]
  );
  if (!rowCount) return res.status(404).json({ error: 'Note not found' });
  res.status(204).end();
}));

app.use('/notes', notes);

// ---------- health, 404, errors ----------

app.get('/healthz', wrap(async (req, res) => {
  await pool.query('SELECT 1');
  res.json({ ok: true });
}));

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request body too large' });
  console.error(err);
  res.status(500).json({ error: 'Internal server error' });
});

// ---------- start ----------

async function start() {
  await pool.query(SCHEMA);
  const server = app.listen(PORT, () => console.log(`Notes API listening on port ${PORT}`));

  const shutdown = () => {
    server.close(() => pool.end().then(() => process.exit(0)));
  };
  process.on('SIGTERM', shutdown);
  process.on('SIGINT', shutdown);
}

start().catch((err) => {
  console.error('Failed to start:', err);
  process.exit(1);
});
```

**Endpoints**

| Method | Path | Body | Notes |
|---|---|---|---|
| POST | `/auth/register` | `{ email, password }` | Returns `{ token }` |
| POST | `/auth/login` | `{ email, password }` | Returns `{ token }` |
| GET | `/notes?limit=&offset=` | | Your notes, newest first |
| POST | `/notes` | `{ title, body? }` | Creates a note |
| GET | `/notes/:id` | | One of your notes |
| PATCH | `/notes/:id` | `{ title?, body? }` | Updates a note |
| DELETE | `/notes/:id` | | Deletes a note |

Send the token as `Authorization: Bearer <token>` on every `/notes` request. A note that belongs to someone else returns 404, the same as one that does not exist.

**Is it ready to deploy?**

Not yet. The core is sound (parameterized queries, hashed passwords, every query filtered by the owner), but I have not run or tested it, and these gaps remain:

- No tests. At minimum, test that user A cannot read, update or delete user B's notes.
- Tokens expire after an hour and cannot be revoked. There is no logout, refresh token, password reset or email verification.
- The rate limiter counts in memory, so it resets on restart and does not share counts across instances. Use a Redis store if you run more than one.
- The schema is created at startup. Move to migrations (node-pg-migrate, Knex) before you change it.
- Production setup is still on you: HTTPS in front of the app, `TRUST_PROXY` set to match your proxy, TLS to the database if it is remote, secrets in your host's secret store, logging, monitoring and database backups.
