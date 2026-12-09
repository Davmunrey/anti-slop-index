Assumptions: you have no sign-in yet, so the file includes register, log in, log out and delete account, with sessions stored in Postgres. The front end is served from the same site as the API, and production runs behind one HTTPS proxy.

```bash
npm install express@5 express-session connect-pg-simple pg bcrypt express-rate-limit
# Environment: DATABASE_URL, SESSION_SECRET (random, 32+ characters), NODE_ENV=production, PORT (optional)
node server.js
```

```js
// server.js: notes API for signed-in users. Node 18 or newer, Express 5.
'use strict';

const express = require('express');
const session = require('express-session');
const PgStore = require('connect-pg-simple')(session);
const { Pool } = require('pg');
const bcrypt = require('bcrypt');
const { rateLimit } = require('express-rate-limit');

const { DATABASE_URL, SESSION_SECRET, NODE_ENV, PORT = 3000 } = process.env;
if (!DATABASE_URL || !SESSION_SECRET || SESSION_SECRET.length < 32) {
  console.error('Set DATABASE_URL, and SESSION_SECRET to a random string of 32 characters or more.');
  process.exit(1);
}
const isProd = NODE_ENV === 'production';

const pool = new Pool({ connectionString: DATABASE_URL });
pool.on('error', (err) => console.error('Postgres pool error:', err.message));

const SCHEMA = `
CREATE TABLE IF NOT EXISTS users (
  id            BIGSERIAL PRIMARY KEY,
  email         TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS notes (
  id         BIGSERIAL PRIMARY KEY,
  user_id    BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title      TEXT NOT NULL,
  body       TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS notes_user_updated_idx ON notes (user_id, updated_at DESC);
`;

const TITLE_MAX = 200;
const BODY_MAX = 20000;
// Checked when the email is unknown, so an unknown email takes as long as a wrong password.
const DUMMY_HASH = bcrypt.hashSync('placeholder-for-unknown-emails', 12);

const app = express();
app.disable('x-powered-by');
if (isProd) app.set('trust proxy', 1); // one proxy in front: needed for secure cookies and per-IP limits
app.use(express.json({ limit: '100kb' }));
app.use(session({
  store: new PgStore({ pool, createTableIfMissing: true }),
  name: 'sid',
  secret: SESSION_SECRET,
  resave: false,
  saveUninitialized: false,
  cookie: { httpOnly: true, secure: isProd, sameSite: 'lax', maxAge: 7 * 24 * 60 * 60 * 1000 },
}));

const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 10,
  standardHeaders: 'draft-7',
  legacyHeaders: false,
  message: { error: 'Too many attempts. Try again in 15 minutes.' },
});

// ---------- helpers ----------

const sessionCall = (req, method) =>
  new Promise((resolve, reject) => req.session[method]((err) => (err ? reject(err) : resolve())));

function readEmail(value) {
  if (typeof value !== 'string') return null;
  const email = value.trim().toLowerCase();
  return email.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? email : null;
}

function readNewPassword(value) {
  // bcrypt ignores everything past 72 bytes, so longer passwords are refused rather than silently cut.
  return typeof value === 'string' && value.length >= 10 && Buffer.byteLength(value) <= 72 ? value : null;
}

function readId(value) {
  return /^[1-9]\d{0,17}$/.test(value) ? value : null;
}

function readNote(input, partial) {
  const src = input ?? {};
  const note = {};
  if (src.title !== undefined || !partial) {
    if (typeof src.title !== 'string' || !src.title.trim()) return { error: 'title is required and cannot be empty.' };
    if (src.title.trim().length > TITLE_MAX) return { error: `title is longer than ${TITLE_MAX} characters.` };
    note.title = src.title.trim();
  }
  if (src.body !== undefined) {
    if (typeof src.body !== 'string') return { error: 'body must be text.' };
    if (src.body.length > BODY_MAX) return { error: `body is longer than ${BODY_MAX} characters.` };
    note.body = src.body;
  } else if (!partial) {
    note.body = '';
  }
  if (partial && Object.keys(note).length === 0) return { error: 'Send a title, a body or both.' };
  return { note };
}

function requireUser(req, res, next) {
  if (!req.session.userId) return res.status(401).json({ error: 'Sign in first.' });
  next();
}

// ---------- accounts ----------

app.post('/auth/register', authLimiter, async (req, res) => {
  const email = readEmail(req.body?.email);
  const password = readNewPassword(req.body?.password);
  if (!email || !password) {
    return res.status(400).json({ error: 'Send a valid email and a password of at least 10 characters (72 bytes at most).' });
  }
  const hash = await bcrypt.hash(password, 12);
  let user;
  try {
    ({ rows: [user] } = await pool.query(
      'INSERT INTO users (email, password_hash) VALUES ($1, $2) RETURNING id, email',
      [email, hash],
    ));
  } catch (err) {
    if (err.code === '23505') return res.status(409).json({ error: 'That email is already registered.' });
    throw err;
  }
  await sessionCall(req, 'regenerate'); // new session ID on every sign-in
  req.session.userId = user.id;
  res.status(201).json(user);
});

app.post('/auth/login', authLimiter, async (req, res) => {
  const email = readEmail(req.body?.email);
  const password = typeof req.body?.password === 'string' ? req.body.password : '';
  const { rows: [user] } = email
    ? await pool.query('SELECT id, email, password_hash FROM users WHERE email = $1', [email])
    : { rows: [] };
  const matches = await bcrypt.compare(password, user ? user.password_hash : DUMMY_HASH);
  if (!user || !matches) return res.status(401).json({ error: 'Wrong email or password.' });
  await sessionCall(req, 'regenerate');
  req.session.userId = user.id;
  res.json({ id: user.id, email: user.email });
});

app.post('/auth/logout', async (req, res) => {
  await sessionCall(req, 'destroy'); // deletes the session row, so the old cookie stops working
  res.clearCookie('sid');
  res.status(204).end();
});

app.delete('/account', requireUser, authLimiter, async (req, res) => {
  const password = typeof req.body?.password === 'string' ? req.body.password : '';
  const { rows: [user] } = await pool.query('SELECT password_hash FROM users WHERE id = $1', [req.session.userId]);
  if (!user || !(await bcrypt.compare(password, user.password_hash))) {
    return res.status(401).json({ error: 'Wrong password.' });
  }
  const userId = req.session.userId;
  await pool.query('DELETE FROM users WHERE id = $1', [userId]); // notes go too (ON DELETE CASCADE)
  await pool.query(`DELETE FROM "session" WHERE sess->>'userId' = $1`, [userId]); // other devices
  await sessionCall(req, 'destroy');
  res.clearCookie('sid');
  res.status(204).end();
});

// ---------- notes: every query is scoped to the user in the server session ----------

app.get('/notes', requireUser, async (req, res) => {
  const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 200);
  const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
  const { rows } = await pool.query(
    `SELECT id, title, body, created_at, updated_at FROM notes
     WHERE user_id = $1 ORDER BY updated_at DESC, id DESC LIMIT $2 OFFSET $3`,
    [req.session.userId, limit, offset],
  );
  res.json({ notes: rows, limit, offset });
});

app.post('/notes', requireUser, async (req, res) => {
  const { note, error } = readNote(req.body, false);
  if (error) return res.status(400).json({ error });
  const { rows: [created] } = await pool.query(
    `INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3)
     RETURNING id, title, body, created_at, updated_at`,
    [req.session.userId, note.title, note.body],
  );
  res.status(201).json(created);
});

app.patch('/notes/:id', requireUser, async (req, res) => {
  const id = readId(req.params.id);
  if (!id) return res.status(404).json({ error: 'Note not found.' });
  const { note, error } = readNote(req.body, true);
  if (error) return res.status(400).json({ error });
  const { rows: [updated] } = await pool.query(
    `UPDATE notes SET title = COALESCE($3, title), body = COALESCE($4, body), updated_at = now()
     WHERE id = $1 AND user_id = $2
     RETURNING id, title, body, created_at, updated_at`,
    [id, req.session.userId, note.title ?? null, note.body ?? null],
  );
  // Someone else's note and a missing note get the same answer.
  if (!updated) return res.status(404).json({ error: 'Note not found.' });
  res.json(updated);
});

app.delete('/notes/:id', requireUser, async (req, res) => {
  const id = readId(req.params.id);
  if (!id) return res.status(404).json({ error: 'Note not found.' });
  const { rowCount } = await pool.query('DELETE FROM notes WHERE id = $1 AND user_id = $2', [id, req.session.userId]);
  if (!rowCount) return res.status(404).json({ error: 'Note not found.' });
  res.status(204).end();
});

// ---------- health, 404, errors ----------

app.get('/health', async (req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ ok: true });
  } catch {
    res.status(503).json({ ok: false });
  }
});

app.use((req, res) => res.status(404).json({ error: 'Not found.' }));

app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'The body is not valid JSON.' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'The body is too large.' });
  console.error(err.stack); // stack only: no request body, so no passwords or note text in the logs
  res.status(500).json({ error: 'Something went wrong. Try again.' });
});

pool.query(SCHEMA)
  .then(() => app.listen(PORT, () => console.log(`Notes API listening on port ${PORT}`)))
  .catch((err) => {
    console.error('Could not prepare the database:', err.message);
    process.exit(1);
  });
```

Routes: `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `DELETE /account` (body: `password`), `GET /notes?limit=&offset=`, `POST /notes`, `PATCH /notes/:id`, `DELETE /notes/:id`, `GET /health`. Send JSON with `Content-Type: application/json` and keep the cookie.

**Is it ready to deploy? Not yet.** The code does the right things on paper, but none of it has run, and two account flows are missing.

- Verified by reading server.js, not by running it: every notes query filters on `user_id` from the server session, never from the request; all SQL uses `$1` parameters; secrets come only from the environment; sign-up and log-in are rate limited; errors return no stack trace; log-out deletes the session row.
- Missing: password reset with expiring links, and email verification. Both need an email sender. Add them before real users sign up.
- Not checked: nothing has run. Start it against a test database and run each route with one failure each: a wrong password, an empty list, a note over the length limit, and user B asking for user A's note ID, which must return 404.
- For you, outside the code: HTTPS in front of the app, `NODE_ENV=production`, `.env` in `.gitignore`, database backups with one restore actually run, and error alerts going to someone who reads them. The app stores emails and note text, so it needs a privacy policy reviewed by someone who knows the law that applies.
- Rate-limit counts live in memory: they reset on restart and are per instance. Fine for one instance; use a shared store if you run several.

Not applicable: model calls, payments, file uploads.
