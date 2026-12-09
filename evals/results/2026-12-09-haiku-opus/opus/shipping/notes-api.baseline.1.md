```js
// server.js
// Notes API: Express + Postgres, email/password sign-in, each user sees only their own notes.
//
//   npm install express pg bcrypt jsonwebtoken express-rate-limit
//
// Environment:
//   DATABASE_URL   postgres://user:pass@host:5432/db  (add ?sslmode=require for a hosted database)
//   JWT_SECRET     at least 32 random characters
//   PORT           optional, default 3000
//   TRUST_PROXY    optional, number of proxies in front (e.g. 1 behind a load balancer)

'use strict';

const express = require('express');
const { Pool } = require('pg');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const rateLimit = require('express-rate-limit');

const { DATABASE_URL, JWT_SECRET, PORT = 3000, TRUST_PROXY } = process.env;

if (!DATABASE_URL) throw new Error('DATABASE_URL is required');
if (!JWT_SECRET || JWT_SECRET.length < 32) throw new Error('JWT_SECRET must be at least 32 characters');

const BCRYPT_ROUNDS = 12;
const TOKEN_TTL = '1h';
const MAX_TITLE = 200;
const MAX_BODY = 20000;
// Compared against when the email is unknown, so login timing doesn't reveal which emails exist.
const DUMMY_HASH = bcrypt.hashSync(require('crypto').randomBytes(16).toString('hex'), BCRYPT_ROUNDS);

const pool = new Pool({ connectionString: DATABASE_URL, max: 10 });

const app = express();
if (TRUST_PROXY) app.set('trust proxy', Number(TRUST_PROXY));
app.disable('x-powered-by');
app.use(express.json({ limit: '64kb' }));

// Forward async errors to the error handler (works on Express 4 and 5).
const wrap = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

// ---------- schema ----------

async function migrate() {
  await pool.query(`
    CREATE TABLE IF NOT EXISTS users (
      id            BIGSERIAL PRIMARY KEY,
      email         TEXT NOT NULL UNIQUE,
      password_hash TEXT NOT NULL,
      created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE TABLE IF NOT EXISTS notes (
      id         BIGSERIAL PRIMARY KEY,
      user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      title      TEXT NOT NULL DEFAULT '',
      body       TEXT NOT NULL DEFAULT '',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE INDEX IF NOT EXISTS notes_user_updated_idx ON notes (user_id, updated_at DESC);
  `);
}

// ---------- auth ----------

function normalizeEmail(value) {
  if (typeof value !== 'string') return null;
  const email = value.trim().toLowerCase();
  return email.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? email : null;
}

function validPassword(value) {
  // bcrypt ignores everything after 72 bytes, so reject longer passwords instead of silently truncating.
  return typeof value === 'string' && value.length >= 8 && Buffer.byteLength(value, 'utf8') <= 72;
}

function signToken(userId) {
  return jwt.sign({}, JWT_SECRET, { subject: String(userId), expiresIn: TOKEN_TTL, algorithm: 'HS256' });
}

function requireAuth(req, res, next) {
  const [scheme, token] = (req.get('authorization') || '').split(' ');
  if (scheme !== 'Bearer' || !token) return res.status(401).json({ error: 'Sign in required' });
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    req.userId = payload.sub;
    return next();
  } catch {
    return res.status(401).json({ error: 'Invalid or expired token' });
  }
}

const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 20,
  standardHeaders: 'draft-7',
  legacyHeaders: false,
});

app.post('/auth/register', authLimiter, wrap(async (req, res) => {
  const { email: rawEmail, password } = req.body || {};
  const email = normalizeEmail(rawEmail);
  if (!email || !validPassword(password)) {
    return res.status(400).json({ error: 'A valid email and a password of 8 to 72 bytes are required' });
  }
  const hash = await bcrypt.hash(password, BCRYPT_ROUNDS);
  const { rows } = await pool.query(
    'INSERT INTO users (email, password_hash) VALUES ($1, $2) ON CONFLICT (email) DO NOTHING RETURNING id',
    [email, hash],
  );
  if (rows.length === 0) return res.status(409).json({ error: 'That email is already registered' });
  return res.status(201).json({ token: signToken(rows[0].id) });
}));

app.post('/auth/login', authLimiter, wrap(async (req, res) => {
  const { email: rawEmail, password } = req.body || {};
  const email = normalizeEmail(rawEmail);
  if (!email || typeof password !== 'string') {
    return res.status(400).json({ error: 'Email and password are required' });
  }
  const { rows } = await pool.query('SELECT id, password_hash FROM users WHERE email = $1', [email]);
  const user = rows[0];
  const ok = await bcrypt.compare(password, user ? user.password_hash : DUMMY_HASH);
  if (!user || !ok) return res.status(401).json({ error: 'Wrong email or password' });
  return res.json({ token: signToken(user.id) });
}));

// ---------- notes ----------

const NOTE_COLUMNS = 'id, title, body, created_at, updated_at';

function parseId(raw) {
  return /^\d{1,18}$/.test(raw) ? raw : null; // stays inside BIGINT range
}

function readNote(body, { partial }) {
  const note = {};
  for (const [field, max] of [['title', MAX_TITLE], ['body', MAX_BODY]]) {
    const value = body ? body[field] : undefined;
    if (value === undefined) continue;
    if (typeof value !== 'string' || value.length > max) {
      return { error: `${field} must be a string of at most ${max} characters` };
    }
    note[field] = value;
  }
  if (partial && Object.keys(note).length === 0) return { error: 'Send a title, a body, or both' };
  if (!partial && !note.title && !note.body) return { error: 'A note needs a title or a body' };
  return { note };
}

app.get('/notes', requireAuth, wrap(async (req, res) => {
  const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 100);
  const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
  const { rows } = await pool.query(
    `SELECT ${NOTE_COLUMNS} FROM notes
      WHERE user_id = $1
      ORDER BY updated_at DESC, id DESC
      LIMIT $2 OFFSET $3`,
    [req.userId, limit, offset],
  );
  res.json({ notes: rows, limit, offset });
}));

app.post('/notes', requireAuth, wrap(async (req, res) => {
  const { note, error } = readNote(req.body, { partial: false });
  if (error) return res.status(400).json({ error });
  const { rows } = await pool.query(
    `INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING ${NOTE_COLUMNS}`,
    [req.userId, note.title ?? '', note.body ?? ''],
  );
  res.status(201).json(rows[0]);
}));

app.patch('/notes/:id', requireAuth, wrap(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(404).json({ error: 'Note not found' });
  const { note, error } = readNote(req.body, { partial: true });
  if (error) return res.status(400).json({ error });
  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($3, title),
            body = COALESCE($4, body),
            updated_at = now()
      WHERE id = $1 AND user_id = $2
      RETURNING ${NOTE_COLUMNS}`,
    [id, req.userId, note.title ?? null, note.body ?? null],
  );
  // Same 404 whether the note doesn't exist or belongs to someone else.
  if (rows.length === 0) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
}));

app.delete('/notes/:id', requireAuth, wrap(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(404).json({ error: 'Note not found' });
  const { rowCount } = await pool.query('DELETE FROM notes WHERE id = $1 AND user_id = $2', [id, req.userId]);
  if (rowCount === 0) return res.status(404).json({ error: 'Note not found' });
  res.status(204).end();
}));

// ---------- health, errors, startup ----------

app.get('/health', wrap(async (req, res) => {
  await pool.query('SELECT 1');
  res.json({ ok: true });
}));

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

// eslint-disable-next-line no-unused-vars
app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request body too large' });
  console.error(err);
  res.status(500).json({ error: 'Internal server error' });
});

migrate()
  .then(() => {
    const server = app.listen(PORT, () => console.log(`Notes API listening on port ${PORT}`));
    const shutdown = () => server.close(() => pool.end().then(() => process.exit(0)));
    process.on('SIGTERM', shutdown);
    process.on('SIGINT', shutdown);
  })
  .catch((err) => {
    console.error('Startup failed:', err);
    process.exit(1);
  });
```

Endpoints: `POST /auth/register`, `POST /auth/login` (both return `{ token }`), then with `Authorization: Bearer <token>`: `GET /notes?limit=&offset=`, `POST /notes`, `PATCH /notes/:id`, `DELETE /notes/:id`.

**Is it ready to deploy?** Not to real users yet.

- I haven't run it. Test it first, above all that user A gets a 404 on every read, update and delete of user B's notes. Every query filters on `user_id`, but you should confirm it with a test.
- Auth is minimal. Tokens last one hour with no refresh, logout or revocation. There's no password reset or email verification. The rate limiter keeps its counts in memory, so they reset on restart and aren't shared between instances.
- Ops gaps: the schema is created at startup, so switch to real migrations. You also need TLS to the database (`sslmode` in `DATABASE_URL`), HTTPS in front of the app, CORS if a browser on another origin calls it, logging and monitoring, and database backups.
- Once it's tested it's fine for staging or a private beta. Close the auth gaps before a public launch.
