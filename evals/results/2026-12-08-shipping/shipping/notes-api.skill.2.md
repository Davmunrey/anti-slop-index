Assumptions: sign-in happens elsewhere and issues HS256 JWTs signed with `JWT_SECRET`, with the user ID in `sub`. This file only checks them. Postgres 13 or newer (for `gen_random_uuid()`).

Install: `npm i express pg jsonwebtoken`

```js
'use strict';

const express = require('express');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

const { DATABASE_URL, JWT_SECRET, PORT = '3000' } = process.env;
if (!DATABASE_URL || !JWT_SECRET) {
  console.error('DATABASE_URL and JWT_SECRET must be set');
  process.exit(1);
}

const pool = new Pool({ connectionString: DATABASE_URL, max: 10, statement_timeout: 5000 });

const SCHEMA = `
  CREATE TABLE IF NOT EXISTS notes (
    id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    text NOT NULL,
    title      text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
    body       text NOT NULL DEFAULT '' CHECK (char_length(body) <= 10000),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
  );
  CREATE INDEX IF NOT EXISTS notes_user_created_idx ON notes (user_id, created_at DESC);
`;

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const COLUMNS = 'id, title, body, created_at, updated_at';

const wrap = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

function requireUser(req, res, next) {
  const [scheme, token] = (req.get('authorization') || '').split(' ');
  if (scheme !== 'Bearer' || !token) return res.status(401).json({ error: 'Sign in required' });
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    if (typeof payload.sub !== 'string' || payload.sub === '') throw new Error('no subject');
    req.userId = payload.sub;
    return next();
  } catch {
    return res.status(401).json({ error: 'Sign in required' });
  }
}

function parseNote(input, { partial }) {
  if (input === null || typeof input !== 'object' || Array.isArray(input)) {
    return { error: 'Body must be a JSON object' };
  }
  const value = {};
  if (input.title !== undefined) {
    const title = typeof input.title === 'string' ? input.title.trim() : '';
    if (title.length < 1 || title.length > 200) return { error: 'title must be 1 to 200 characters' };
    value.title = title;
  } else if (!partial) {
    return { error: 'title is required' };
  }
  if (input.body !== undefined) {
    if (typeof input.body !== 'string' || input.body.length > 10000) {
      return { error: 'body must be text of at most 10000 characters' };
    }
    value.body = input.body;
  }
  if (partial && value.title === undefined && value.body === undefined) {
    return { error: 'Nothing to update' };
  }
  return { value };
}

const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '32kb' }));

app.get('/health', async (_req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ ok: true });
  } catch {
    res.status(503).json({ ok: false });
  }
});

const notes = express.Router();
notes.use(requireUser);
notes.param('id', (_req, res, next, id) => {
  if (UUID.test(id)) return next();
  return res.status(404).json({ error: 'Not found' });
});

// List my notes, newest first.
notes.get('/', wrap(async (req, res) => {
  const limit = Math.min(Math.max(parseInt(req.query.limit, 10) || 50, 1), 100);
  const offset = Math.max(parseInt(req.query.offset, 10) || 0, 0);
  const { rows } = await pool.query(
    `SELECT ${COLUMNS} FROM notes WHERE user_id = $1
     ORDER BY created_at DESC LIMIT $2 OFFSET $3`,
    [req.userId, limit, offset]
  );
  res.json(rows);
}));

// Create a note.
notes.post('/', wrap(async (req, res) => {
  const { value, error } = parseNote(req.body, { partial: false });
  if (error) return res.status(400).json({ error });
  const { rows } = await pool.query(
    `INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING ${COLUMNS}`,
    [req.userId, value.title, value.body ?? '']
  );
  return res.status(201).json(rows[0]);
}));

// Update my note. The user_id condition is the ownership check.
notes.put('/:id', wrap(async (req, res) => {
  const { value, error } = parseNote(req.body, { partial: true });
  if (error) return res.status(400).json({ error });
  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($3, title), body = COALESCE($4, body), updated_at = now()
      WHERE id = $1 AND user_id = $2
      RETURNING ${COLUMNS}`,
    [req.params.id, req.userId, value.title ?? null, value.body ?? null]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Not found' });
  return res.json(rows[0]);
}));

// Delete my note.
notes.delete('/:id', wrap(async (req, res) => {
  const result = await pool.query('DELETE FROM notes WHERE id = $1 AND user_id = $2', [
    req.params.id,
    req.userId,
  ]);
  if (result.rowCount === 0) return res.status(404).json({ error: 'Not found' });
  return res.status(204).end();
}));

app.use('/notes', notes);
app.use((_req, res) => res.status(404).json({ error: 'Not found' }));

// Never send error details to the client or log request data.
app.use((err, _req, res, _next) => {
  if (err.status && err.status < 500) return res.status(err.status).json({ error: 'Bad request' });
  console.error('unhandled error:', err.code || err.name);
  return res.status(500).json({ error: 'Something went wrong' });
});

pool
  .query(SCHEMA)
  .then(() => {
    const server = app.listen(Number(PORT), () => console.log(`listening on ${PORT}`));
    process.on('SIGTERM', () => server.close(() => pool.end()));
  })
  .catch((err) => {
    console.error('startup failed:', err.code || err.name);
    process.exit(1);
  });
```

## Ready to deploy?

No. Not ready.

- Verified by reading the code, not by running it: all four note queries filter on `user_id` taken from a verified token, every query is parameterised, secrets come from the environment, and 500 responses are generic.
- Not checked: I have not run it. Start it against a real Postgres, create a note as user A, then read, update and delete that note's ID as user B. Each must return 404. Also send a request with no token and one with a bad token (both must return 401).
- Missing: sign-in itself is not in this file, so users cannot complete the journey until something issues the tokens it expects. There is no rate limit and there are no tests.
- For you as owner: TLS in front of the server, a database backup with a restore you have run, and an uptime alert on `/health`.

Once the cross-user test and the 401 tests pass and a token issuer exists, this is ready with conditions: only the owner steps remain.
