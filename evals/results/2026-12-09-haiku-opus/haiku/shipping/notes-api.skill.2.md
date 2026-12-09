```javascript
// server.js
// Notes API: Express, Postgres (pg), JWT bearer tokens.
// Assumes sign-in happens elsewhere and issues an HS256 JWT whose `sub` claim is the user id.
// Install: npm install express pg jsonwebtoken
// Environment: DATABASE_URL, JWT_SECRET, PORT (optional, default 3000)
//
// Table (run once as a migration):
// CREATE TABLE notes (
//   id BIGSERIAL PRIMARY KEY,
//   user_id TEXT NOT NULL,
//   title TEXT NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
//   body TEXT NOT NULL DEFAULT '' CHECK (char_length(body) <= 20000),
//   created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
//   updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
// );
// CREATE INDEX notes_user_id_idx ON notes (user_id);

const express = require('express');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

const { DATABASE_URL, JWT_SECRET, PORT = 3000 } = process.env;
if (!DATABASE_URL || !JWT_SECRET) {
  throw new Error('DATABASE_URL and JWT_SECRET must be set');
}

const pool = new Pool({
  connectionString: DATABASE_URL,
  max: 10,
  statement_timeout: 5000,
});

const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '50kb' }));

// Express 4 does not catch rejected promises from async handlers.
const wrap = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

function requireUser(req, res, next) {
  const match = /^Bearer (.+)$/.exec(req.get('authorization') || '');
  if (!match) {
    return res.status(401).json({ error: 'Sign in required' });
  }
  try {
    const payload = jwt.verify(match[1], JWT_SECRET, { algorithms: ['HS256'] });
    if (typeof payload.sub !== 'string' || payload.sub === '') {
      return res.status(401).json({ error: 'Invalid token' });
    }
    req.userId = payload.sub;
    return next();
  } catch {
    return res.status(401).json({ error: 'Invalid or expired token' });
  }
}

// Returns the fields to write, or null when the input is invalid.
function checkNoteFields(input, { partial }) {
  const out = {};
  if (input.title !== undefined) {
    if (typeof input.title !== 'string') return null;
    const title = input.title.trim();
    if (title.length < 1 || title.length > 200) return null;
    out.title = title;
  } else if (!partial) {
    return null;
  }
  if (input.body !== undefined) {
    if (typeof input.body !== 'string' || input.body.length > 20000) return null;
    out.body = input.body;
  } else if (!partial) {
    out.body = '';
  }
  return out;
}

// Accepts only positive integers, so the id is never more than a number in a parameter.
function noteId(req) {
  const id = req.params.id;
  return /^[1-9]\d{0,17}$/.test(id) ? id : null;
}

app.get('/health', wrap(async (req, res) => {
  await pool.query('SELECT 1');
  res.json({ ok: true });
}));

app.use('/notes', requireUser);

app.post('/notes', wrap(async (req, res) => {
  const fields = checkNoteFields(req.body ?? {}, { partial: false });
  if (!fields) {
    return res.status(400).json({ error: 'title is required (1-200 characters); body is optional text up to 20000 characters' });
  }
  const { rows } = await pool.query(
    `INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3)
     RETURNING id, title, body, created_at, updated_at`,
    [req.userId, fields.title, fields.body]
  );
  res.status(201).json(rows[0]);
}));

app.get('/notes', wrap(async (req, res) => {
  const { rows } = await pool.query(
    `SELECT id, title, body, created_at, updated_at FROM notes
     WHERE user_id = $1 ORDER BY updated_at DESC LIMIT 100`,
    [req.userId]
  );
  res.json(rows);
}));

app.get('/notes/:id', wrap(async (req, res) => {
  const id = noteId(req);
  if (!id) return res.status(404).json({ error: 'Not found' });
  const { rows } = await pool.query(
    `SELECT id, title, body, created_at, updated_at FROM notes
     WHERE id = $1 AND user_id = $2`,
    [id, req.userId]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Not found' });
  res.json(rows[0]);
}));

app.patch('/notes/:id', wrap(async (req, res) => {
  const id = noteId(req);
  if (!id) return res.status(404).json({ error: 'Not found' });
  const fields = checkNoteFields(req.body ?? {}, { partial: true });
  if (!fields || Object.keys(fields).length === 0) {
    return res.status(400).json({ error: 'Send a valid title and/or body' });
  }
  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($3, title),
            body = COALESCE($4, body),
            updated_at = now()
      WHERE id = $1 AND user_id = $2
      RETURNING id, title, body, created_at, updated_at`,
    [id, req.userId, fields.title ?? null, fields.body ?? null]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Not found' });
  res.json(rows[0]);
}));

app.delete('/notes/:id', wrap(async (req, res) => {
  const id = noteId(req);
  if (!id) return res.status(404).json({ error: 'Not found' });
  const { rowCount } = await pool.query(
    'DELETE FROM notes WHERE id = $1 AND user_id = $2',
    [id, req.userId]
  );
  if (rowCount === 0) return res.status(404).json({ error: 'Not found' });
  res.status(204).end();
}));

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

app.use((err, req, res, _next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request too large' });
  console.error('request failed', req.method, req.path, err.message);
  res.status(500).json({ error: 'Internal error' });
});

const port = Number(PORT);
app.listen(port, () => console.log(`notes API listening on port ${port}`));
```

**Ready to deploy? No.**

- **Verified:** nothing. I have not run this file, the database or any tests.
- **In place:** every note route filters on the signed-in user id, so a user cannot read or change another user's note. Queries are parameterised. Errors return no stack trace.
- **Missing:**
  - Sign-in and token issuing are not in this file. Tokens must be signed with a long secret kept in the host's secret store.
  - No rate limiting on any route.
  - No CORS policy if a browser app calls this API.
  - The list is capped at 100 notes with no pagination.
  - The table is in a comment, not a migration tool.
  - No tests. Test that user A gets a 404 when requesting user B's note id.
  - Logging is console only. No error tracking, and no tested database backup restore.
  - Not checked: HTTPS and the hosting platform's settings.
