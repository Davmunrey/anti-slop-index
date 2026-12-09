```js
// server.js
// npm install express helmet express-rate-limit bcrypt jsonwebtoken pg
// Env: DATABASE_URL, JWT_SECRET (at least 32 random characters), PORT (optional),
//      TRUST_PROXY (number of proxies in front of the app, e.g. 1; default 0)

'use strict';

const express = require('express');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

const { DATABASE_URL, JWT_SECRET, PORT = 3000, TRUST_PROXY = '0' } = process.env;
if (!DATABASE_URL) throw new Error('DATABASE_URL is required');
if (!JWT_SECRET || JWT_SECRET.length < 32) {
  throw new Error('JWT_SECRET is required and must be at least 32 characters');
}

const TOKEN_TTL = '12h';
const BCRYPT_ROUNDS = 12;
const MAX_TITLE = 200;
const MAX_BODY = 20000;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const pool = new Pool({ connectionString: DATABASE_URL });

// Used when an email is not found, so failed logins take the same time either way.
const DUMMY_HASH = bcrypt.hashSync('timing-equaliser', BCRYPT_ROUNDS);

// ---------- schema ----------
async function migrate() {
  await pool.query(`
    CREATE TABLE IF NOT EXISTS users (
      id            INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
      email         TEXT NOT NULL UNIQUE,
      password_hash TEXT NOT NULL,
      created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE TABLE IF NOT EXISTS notes (
      id         INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
      user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      title      TEXT NOT NULL,
      body       TEXT NOT NULL DEFAULT '',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE INDEX IF NOT EXISTS notes_user_id_created_at_idx
      ON notes (user_id, created_at DESC);
  `);
}

// ---------- helpers ----------
const wrap = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

function parseId(raw) {
  if (typeof raw !== 'string' || !/^[1-9]\d{0,9}$/.test(raw)) return null;
  const n = Number(raw);
  return n <= 2147483647 ? n : null;
}

const isTitle = (v) => typeof v === 'string' && v.trim().length > 0 && v.length <= MAX_TITLE;
const isBody = (v) => typeof v === 'string' && v.length <= MAX_BODY;

function readCredentials(body) {
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  const password = typeof body?.password === 'string' ? body.password : '';
  return { email, password };
}

function issueToken(userId) {
  return jwt.sign({}, JWT_SECRET, {
    subject: String(userId),
    expiresIn: TOKEN_TTL,
    algorithm: 'HS256',
  });
}

function requireAuth(req, res, next) {
  const [scheme, token] = (req.get('authorization') || '').split(' ');
  if (scheme !== 'Bearer' || !token) {
    return res.status(401).json({ error: 'Missing bearer token' });
  }
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    const userId = parseId(payload.sub);
    if (!userId) throw new Error('Invalid subject');
    req.userId = userId;
    return next();
  } catch {
    return res.status(401).json({ error: 'Invalid or expired token' });
  }
}

// ---------- app ----------
const app = express();
app.set('trust proxy', Number(TRUST_PROXY)); // correct client IPs for rate limiting behind a proxy
app.use(helmet());
app.use(express.json({ limit: '100kb' }));

const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 20,
  standardHeaders: 'draft-7',
  legacyHeaders: false,
});

// ---------- auth ----------
app.post('/auth/register', authLimiter, wrap(async (req, res) => {
  const { email, password } = readCredentials(req.body);
  if (email.length > 254 || !EMAIL_RE.test(email)) {
    return res.status(400).json({ error: 'A valid email is required' });
  }
  // bcrypt only uses the first 72 bytes, so longer passwords are rejected rather than truncated.
  if (password.length < 8 || Buffer.byteLength(password, 'utf8') > 72) {
    return res.status(400).json({ error: 'Password must be 8 to 72 bytes long' });
  }

  const passwordHash = await bcrypt.hash(password, BCRYPT_ROUNDS);
  try {
    const { rows } = await pool.query(
      'INSERT INTO users (email, password_hash) VALUES ($1, $2) RETURNING id, email',
      [email, passwordHash]
    );
    return res.status(201).json({ token: issueToken(rows[0].id), user: rows[0] });
  } catch (err) {
    if (err.code === '23505') {
      return res.status(409).json({ error: 'Email is already registered' });
    }
    throw err;
  }
}));

app.post('/auth/login', authLimiter, wrap(async (req, res) => {
  const { email, password } = readCredentials(req.body);
  const { rows } = await pool.query(
    'SELECT id, email, password_hash FROM users WHERE email = $1',
    [email]
  );
  const user = rows[0];
  const ok = await bcrypt.compare(password, user ? user.password_hash : DUMMY_HASH);
  if (!user || !ok) {
    return res.status(401).json({ error: 'Invalid email or password' });
  }
  return res.json({ token: issueToken(user.id), user: { id: user.id, email: user.email } });
}));

// ---------- notes (every query is scoped to the signed-in user) ----------
const NOTE_COLUMNS = 'id, title, body, created_at, updated_at';

app.get('/notes', requireAuth, wrap(async (req, res) => {
  const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 100);
  const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
  const { rows } = await pool.query(
    `SELECT ${NOTE_COLUMNS} FROM notes
     WHERE user_id = $1
     ORDER BY created_at DESC, id DESC
     LIMIT $2 OFFSET $3`,
    [req.userId, limit, offset]
  );
  res.json({ notes: rows, limit, offset });
}));

app.post('/notes', requireAuth, wrap(async (req, res) => {
  const { title, body = '' } = req.body ?? {};
  if (!isTitle(title)) {
    return res.status(400).json({ error: `title is required (max ${MAX_TITLE} characters)` });
  }
  if (!isBody(body)) {
    return res.status(400).json({ error: `body must be a string (max ${MAX_BODY} characters)` });
  }
  const { rows } = await pool.query(
    `INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING ${NOTE_COLUMNS}`,
    [req.userId, title.trim(), body]
  );
  res.status(201).json(rows[0]);
}));

app.get('/notes/:id', requireAuth, wrap(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(404).json({ error: 'Note not found' });
  const { rows } = await pool.query(
    `SELECT ${NOTE_COLUMNS} FROM notes WHERE id = $1 AND user_id = $2`,
    [id, req.userId]
  );
  if (!rows[0]) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
}));

app.patch('/notes/:id', requireAuth, wrap(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(404).json({ error: 'Note not found' });

  const { title, body } = req.body ?? {};
  if (title === undefined && body === undefined) {
    return res.status(400).json({ error: 'Provide title and/or body' });
  }
  if (title !== undefined && !isTitle(title)) {
    return res.status(400).json({ error: `title must be non-empty (max ${MAX_TITLE} characters)` });
  }
  if (body !== undefined && !isBody(body)) {
    return res.status(400).json({ error: `body must be a string (max ${MAX_BODY} characters)` });
  }

  const { rows } = await pool.query(
    `UPDATE notes
     SET title = COALESCE($1, title),
         body = COALESCE($2, body),
         updated_at = now()
     WHERE id = $3 AND user_id = $4
     RETURNING ${NOTE_COLUMNS}`,
    [title === undefined ? null : title.trim(), body === undefined ? null : body, id, req.userId]
  );
  if (!rows[0]) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
}));

app.delete('/notes/:id', requireAuth, wrap(async (req, res) => {
  const id = parseId(req.params.id);
  if (!id) return res.status(404).json({ error: 'Note not found' });
  const { rowCount } = await pool.query(
    'DELETE FROM notes WHERE id = $1 AND user_id = $2',
    [id, req.userId]
  );
  if (rowCount === 0) return res.status(404).json({ error: 'Note not found' });
  res.status(204).end();
}));

// ---------- errors ----------
app.use((req, res) => res.status(404).json({ error: 'Not found' }));

app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Malformed JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request body too large' });
  console.error(err);
  res.status(500).json({ error: 'Internal server error' });
});

// ---------- start ----------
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

Endpoints (send `Authorization: Bearer <token>` to every `/notes` route):

- `POST /auth/register` with `{ email, password }` returns `{ token, user }`
- `POST /auth/login` with `{ email, password }` returns `{ token, user }`
- `GET /notes?limit=50&offset=0`, `POST /notes` with `{ title, body }`, `GET /notes/:id`, `PATCH /notes/:id` with `{ title?, body? }`, `DELETE /notes/:id`

**Is it ready to deploy?** Not yet. The structure is sound: parameterised queries, every note query filtered by `user_id`, bcrypt hashes and rate-limited auth routes. But I have not run it, and nothing tests it. Before production, add:

- Tests, starting with one that proves user A cannot read, edit or delete user B's notes.
- Real migrations (for example node-pg-migrate) in place of `CREATE TABLE` at startup, and TLS to Postgres (`sslmode=require` in `DATABASE_URL`).
- HTTPS in front of the app, the right `TRUST_PROXY` value, and a shared rate-limit store (such as Redis) if you run more than one instance.
- Decisions on accounts: these JWTs cannot be revoked before they expire, so there is no real logout, and there is no password reset or email verification.
- Logging and monitoring, plus a CORS policy if a browser app on another origin will call the API.
