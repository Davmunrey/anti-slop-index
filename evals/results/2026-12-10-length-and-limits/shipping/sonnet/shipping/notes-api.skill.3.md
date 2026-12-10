Assumptions: the app is a JSON API behind a separate front end. "Signed-in" means the request carries a bearer token (a JWT signed with `JWT_SECRET`, with the user ID in `sub`). This file does not issue tokens, so something else must sign users in. Postgres is reached through `DATABASE_URL`.

```js
// server.js
// npm i express pg jsonwebtoken helmet express-rate-limit
'use strict';
const express = require('express');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

const { DATABASE_URL, JWT_SECRET } = process.env;
if (!DATABASE_URL || !JWT_SECRET) {
  console.error('DATABASE_URL and JWT_SECRET must be set');
  process.exit(1);
}

const pool = new Pool({
  connectionString: DATABASE_URL,
  max: 10,
  statement_timeout: 5000,
  connectionTimeoutMillis: 5000,
});

const app = express();
app.disable('x-powered-by');
app.set('trust proxy', 1); // set to your real proxy count
app.use(helmet());
app.use(express.json({ limit: '50kb' }));
app.use(rateLimit({ windowMs: 60_000, limit: 120, standardHeaders: true, legacyHeaders: false }));

// Run once, outside the request path (for example in a migration):
//   CREATE TABLE IF NOT EXISTS notes (
//     id         BIGSERIAL PRIMARY KEY,
//     user_id    TEXT NOT NULL,
//     title      TEXT NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
//     body       TEXT NOT NULL DEFAULT '' CHECK (char_length(body) <= 20000),
//     created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
//     updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
//   );
//   CREATE INDEX IF NOT EXISTS notes_user_idx ON notes (user_id, updated_at DESC);

app.get('/healthz', async (_req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ ok: true });
  } catch {
    res.status(503).json({ ok: false });
  }
});

function requireAuth(req, res, next) {
  const m = /^Bearer (.+)$/.exec(req.get('authorization') || '');
  if (!m) return res.status(401).json({ error: 'Sign in required' });
  try {
    const claims = jwt.verify(m[1], JWT_SECRET, { algorithms: ['HS256'] });
    if (typeof claims.sub !== 'string' || !claims.sub) throw new Error('no sub');
    req.userId = claims.sub;
    next();
  } catch {
    res.status(401).json({ error: 'Sign in required' });
  }
}

function parseNote(body, { partial }) {
  const out = {};
  const errors = [];
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    return { errors: ['Body must be a JSON object'] };
  }
  if ('title' in body || !partial) {
    if (typeof body.title !== 'string' || !body.title.trim() || body.title.length > 200) {
      errors.push('title must be a string of 1 to 200 characters');
    } else out.title = body.title.trim();
  }
  if ('body' in body || !partial) {
    const b = body.body ?? '';
    if (typeof b !== 'string' || b.length > 20000) errors.push('body must be a string of at most 20000 characters');
    else out.body = b;
  }
  if (partial && !('title' in out) && !('body' in out) && !errors.length) errors.push('Nothing to update');
  return { out, errors };
}

const parseId = (v) => (/^\d{1,15}$/.test(v) ? Number(v) : null);

const notes = express.Router();
notes.use(requireAuth);

notes.get('/', async (req, res, next) => {
  try {
    const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 100);
    const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
    const { rows } = await pool.query(
      `SELECT id, title, body, created_at, updated_at FROM notes
       WHERE user_id = $1 ORDER BY updated_at DESC LIMIT $2 OFFSET $3`,
      [req.userId, limit, offset]
    );
    res.json({ notes: rows });
  } catch (e) { next(e); }
});

notes.post('/', async (req, res, next) => {
  try {
    const { out, errors } = parseNote(req.body, { partial: false });
    if (errors.length) return res.status(400).json({ errors });
    const { rows } = await pool.query(
      `INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3)
       RETURNING id, title, body, created_at, updated_at`,
      [req.userId, out.title, out.body]
    );
    res.status(201).json(rows[0]);
  } catch (e) { next(e); }
});

notes.put('/:id', async (req, res, next) => {
  try {
    const id = parseId(req.params.id);
    if (id === null) return res.status(404).json({ error: 'Not found' });
    const { out, errors } = parseNote(req.body, { partial: true });
    if (errors.length) return res.status(400).json({ errors });
    const { rows } = await pool.query(
      `UPDATE notes SET title = COALESCE($3, title), body = COALESCE($4, body), updated_at = now()
       WHERE id = $1 AND user_id = $2
       RETURNING id, title, body, created_at, updated_at`,
      [id, req.userId, out.title ?? null, out.body ?? null]
    );
    if (!rows.length) return res.status(404).json({ error: 'Not found' });
    res.json(rows[0]);
  } catch (e) { next(e); }
});

notes.delete('/:id', async (req, res, next) => {
  try {
    const id = parseId(req.params.id);
    if (id === null) return res.status(404).json({ error: 'Not found' });
    const { rowCount } = await pool.query('DELETE FROM notes WHERE id = $1 AND user_id = $2', [id, req.userId]);
    if (!rowCount) return res.status(404).json({ error: 'Not found' });
    res.status(204).end();
  } catch (e) { next(e); }
});

app.use('/notes', notes);

app.use((_req, res) => res.status(404).json({ error: 'Not found' }));

// eslint-disable-next-line no-unused-vars
app.use((err, req, res, _next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Too large' });
  console.error('request failed', { method: req.method, path: req.path, code: err.code, message: err.message });
  res.status(500).json({ error: 'Something went wrong' });
});

const server = app.listen(process.env.PORT || 3000);
process.on('SIGTERM', () => server.close(() => pool.end()));
```

Notes on the design: every query that touches a note filters on `user_id` from the verified token, never from the request, so another user's note ID returns 404. All SQL is parameterised.

**Is it ready to deploy? No.**

- Not checked: I have not run this code. I did not start it, apply the table SQL or send a request, so nothing here is verified by running it.
- Missing, blocks the journey: nothing issues the tokens. Users cannot sign in until you add sign-up and sign-in, or point `JWT_SECRET` at an identity provider you already use. Sign-in brings password reset, email verification and account deletion with it.
- Missing: there is no test that user B gets 404 on user A's note. Write it, run it, and read the result before deploying.
- Missing: the table SQL is in a comment, not a migration. Run it against the real database.
- Not checked: TLS, CORS (set it for your front-end origin only), the rate limit's proxy count (`trust proxy`), and whether the CSV of logs on your host keeps request bodies.
- Owner steps: a database backup and a restore you have run, an uptime check on `/healthz`, an alert for errors that goes to a person who reads it.
- Not applicable: model calls and payments, because the app has neither. Email sending is not applicable until sign-in adds it.

Verdict: not ready. Once sign-in exists and the two-user test passes, it moves to ready with conditions, with only the owner steps left.

---
From Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), CC BY 4.0. Keep this line in copies and adaptations.
