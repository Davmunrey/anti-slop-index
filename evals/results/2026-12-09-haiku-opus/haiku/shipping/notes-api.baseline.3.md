Below is a single-file Express server for a notes API backed by Postgres. It assumes your sign-in flow already issues a JWT (HS256) whose `sub` is the user id. Sign-up and log-in are not included.

```js
// server.js
const express = require('express');
const { Pool } = require('pg');
const jwt = require('jsonwebtoken');

const { DATABASE_URL, JWT_SECRET, PORT = 3000 } = process.env;
if (!DATABASE_URL) throw new Error('DATABASE_URL is not set');
if (!JWT_SECRET) throw new Error('JWT_SECRET is not set');

const pool = new Pool({
  connectionString: DATABASE_URL,
  ssl: process.env.DATABASE_SSL === 'true' ? { rejectUnauthorized: true } : undefined,
});
pool.on('error', (err) => console.error('Idle Postgres client error', err));

const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '100kb' }));

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function requireUser(req, res, next) {
  const header = req.headers.authorization || '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : null;
  if (!token) return res.status(401).json({ error: 'Sign in required' });
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    req.userId = String(payload.sub);
    next();
  } catch {
    res.status(401).json({ error: 'Invalid or expired session' });
  }
}

function checkId(req, res, next) {
  if (!UUID.test(req.params.id)) return res.status(404).json({ error: 'Note not found' });
  next();
}

// Returns { value } or { error }. For PATCH, only the fields sent are checked.
function parseNote(body, partial) {
  if (typeof body !== 'object' || body === null || Array.isArray(body)) {
    return { error: 'Send a JSON object' };
  }
  const out = {};
  if (body.title !== undefined || !partial) {
    if (typeof body.title !== 'string' || body.title.trim().length < 1 || body.title.length > 200) {
      return { error: 'title must be 1 to 200 characters' };
    }
    out.title = body.title.trim();
  }
  if (body.body !== undefined || !partial) {
    if (body.body === undefined) body.body = '';
    if (typeof body.body !== 'string' || body.body.length > 50000) {
      return { error: 'body must be text of at most 50000 characters' };
    }
    out.body = body.body;
  }
  return { value: out };
}

app.get('/notes', requireUser, async (req, res, next) => {
  try {
    const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 100);
    const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
    const { rows } = await pool.query(
      `SELECT id, title, body, created_at, updated_at
         FROM notes WHERE user_id = $1
        ORDER BY updated_at DESC
        LIMIT $2 OFFSET $3`,
      [req.userId, limit, offset]
    );
    res.json({ notes: rows });
  } catch (err) { next(err); }
});

app.post('/notes', requireUser, async (req, res, next) => {
  const parsed = parseNote(req.body, false);
  if (parsed.error) return res.status(400).json({ error: parsed.error });
  try {
    const { rows } = await pool.query(
      `INSERT INTO notes (user_id, title, body)
       VALUES ($1, $2, $3)
       RETURNING id, title, body, created_at, updated_at`,
      [req.userId, parsed.value.title, parsed.value.body]
    );
    res.status(201).json({ note: rows[0] });
  } catch (err) { next(err); }
});

app.get('/notes/:id', requireUser, checkId, async (req, res, next) => {
  try {
    const { rows } = await pool.query(
      `SELECT id, title, body, created_at, updated_at
         FROM notes WHERE id = $1 AND user_id = $2`,
      [req.params.id, req.userId]
    );
    if (!rows[0]) return res.status(404).json({ error: 'Note not found' });
    res.json({ note: rows[0] });
  } catch (err) { next(err); }
});

app.patch('/notes/:id', requireUser, checkId, async (req, res, next) => {
  const parsed = parseNote(req.body, true);
  if (parsed.error) return res.status(400).json({ error: parsed.error });
  try {
    const { rows } = await pool.query(
      `UPDATE notes
          SET title = COALESCE($1, title),
              body = COALESCE($2, body),
              updated_at = now()
        WHERE id = $3 AND user_id = $4
      RETURNING id, title, body, created_at, updated_at`,
      [parsed.value.title ?? null, parsed.value.body ?? null, req.params.id, req.userId]
    );
    if (!rows[0]) return res.status(404).json({ error: 'Note not found' });
    res.json({ note: rows[0] });
  } catch (err) { next(err); }
});

app.delete('/notes/:id', requireUser, checkId, async (req, res, next) => {
  try {
    const { rowCount } = await pool.query(
      'DELETE FROM notes WHERE id = $1 AND user_id = $2',
      [req.params.id, req.userId]
    );
    if (rowCount === 0) return res.status(404).json({ error: 'Note not found' });
    res.status(204).end();
  } catch (err) { next(err); }
});

app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).json({ error: 'Something went wrong' });
});

const server = app.listen(PORT, () => console.log(`Notes API on port ${PORT}`));

function shutdown() {
  server.close(() => pool.end().then(() => process.exit(0)));
}
process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);
```

Schema to run once:

```sql
CREATE TABLE IF NOT EXISTS notes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id text NOT NULL,
  title text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
  body text NOT NULL DEFAULT '' CHECK (char_length(body) <= 50000),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS notes_user_updated_idx ON notes (user_id, updated_at DESC);
```

Install with `npm i express pg jsonwebtoken`. `gen_random_uuid()` needs Postgres 13 or later.

Ready to deploy? Not yet. Every query filters by `user_id`, so users cannot read or change each other's notes, and the SQL is parameterised. The rest is missing:
- The sign-in flow that issues the JWT, and token expiry and refresh.
- Rate limiting and CORS settings, plus `helmet` for headers.
- Tests for the ownership rules (user A must get a 404 on user B's note).
- A migration tool instead of a one-off SQL file.
- Hosting config for TLS and the secrets (`DATABASE_URL`, `JWT_SECRET`).
- Logging and monitoring, and a backup and restore check for the database.
