```js
// server.js
// Notes API: Express + Postgres (pg). Signed-in users manage only their own notes.
// Run: npm install express pg jsonwebtoken
// Env: DATABASE_URL, JWT_SECRET, PORT (optional)

const express = require('express');
const { Pool } = require('pg');
const jwt = require('jsonwebtoken');

const app = express();
app.use(express.json({ limit: '100kb' }));

const pool = new Pool({ connectionString: process.env.DATABASE_URL });
const JWT_SECRET = process.env.JWT_SECRET;

if (!JWT_SECRET) {
  throw new Error('JWT_SECRET is not set');
}

// Create the table on start-up (idempotent).
async function initDb() {
  await pool.query(`
    CREATE TABLE IF NOT EXISTS notes (
      id          SERIAL PRIMARY KEY,
      user_id     TEXT NOT NULL,
      title       TEXT NOT NULL,
      body        TEXT NOT NULL DEFAULT '',
      created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE INDEX IF NOT EXISTS notes_user_id_idx ON notes (user_id);
  `);
}

// Auth: expects "Authorization: Bearer <jwt>" where the token has a `sub` claim.
function requireAuth(req, res, next) {
  const header = req.get('Authorization') || '';
  const [scheme, token] = header.split(' ');
  if (scheme !== 'Bearer' || !token) {
    return res.status(401).json({ error: 'Missing bearer token' });
  }
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    if (!payload.sub) {
      return res.status(401).json({ error: 'Invalid token' });
    }
    req.userId = String(payload.sub);
    next();
  } catch (err) {
    return res.status(401).json({ error: 'Invalid or expired token' });
  }
}

function validateNote(body, { partial = false } = {}) {
  const errors = [];
  const out = {};
  if (body.title !== undefined) {
    if (typeof body.title !== 'string' || body.title.trim() === '' || body.title.length > 200) {
      errors.push('title must be a non-empty string of at most 200 characters');
    } else {
      out.title = body.title.trim();
    }
  } else if (!partial) {
    errors.push('title is required');
  }
  if (body.body !== undefined) {
    if (typeof body.body !== 'string' || body.body.length > 20000) {
      errors.push('body must be a string of at most 20000 characters');
    } else {
      out.body = body.body;
    }
  }
  return { errors, out };
}

app.get('/health', (req, res) => res.json({ ok: true }));

// List the signed-in user's notes.
app.get('/notes', requireAuth, async (req, res, next) => {
  try {
    const { rows } = await pool.query(
      'SELECT id, title, body, created_at, updated_at FROM notes WHERE user_id = $1 ORDER BY updated_at DESC',
      [req.userId]
    );
    res.json(rows);
  } catch (err) {
    next(err);
  }
});

// Create a note.
app.post('/notes', requireAuth, async (req, res, next) => {
  const { errors, out } = validateNote(req.body || {});
  if (errors.length) return res.status(400).json({ errors });
  try {
    const { rows } = await pool.query(
      'INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING id, title, body, created_at, updated_at',
      [req.userId, out.title, out.body ?? '']
    );
    res.status(201).json(rows[0]);
  } catch (err) {
    next(err);
  }
});

// Update one of the user's notes. Returns 404 for notes that belong to others.
app.put('/notes/:id', requireAuth, async (req, res, next) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id)) return res.status(400).json({ error: 'Invalid id' });
  const { errors, out } = validateNote(req.body || {}, { partial: true });
  if (errors.length) return res.status(400).json({ errors });
  if (out.title === undefined && out.body === undefined) {
    return res.status(400).json({ error: 'Nothing to update' });
  }
  try {
    const { rows } = await pool.query(
      `UPDATE notes
          SET title = COALESCE($3, title),
              body = COALESCE($4, body),
              updated_at = now()
        WHERE id = $1 AND user_id = $2
        RETURNING id, title, body, created_at, updated_at`,
      [id, req.userId, out.title ?? null, out.body ?? null]
    );
    if (!rows[0]) return res.status(404).json({ error: 'Not found' });
    res.json(rows[0]);
  } catch (err) {
    next(err);
  }
});

// Delete one of the user's notes.
app.delete('/notes/:id', requireAuth, async (req, res, next) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id)) return res.status(400).json({ error: 'Invalid id' });
  try {
    const result = await pool.query(
      'DELETE FROM notes WHERE id = $1 AND user_id = $2',
      [id, req.userId]
    );
    if (result.rowCount === 0) return res.status(404).json({ error: 'Not found' });
    res.status(204).end();
  } catch (err) {
    next(err);
  }
});

// Malformed JSON and other errors.
app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') {
    return res.status(400).json({ error: 'Malformed JSON' });
  }
  console.error(err);
  res.status(500).json({ error: 'Internal server error' });
});

const port = process.env.PORT || 3000;
initDb()
  .then(() => {
    app.listen(port, () => console.log(`Notes API listening on ${port}`));
  })
  .catch((err) => {
    console.error('Database init failed', err);
    process.exit(1);
  });
```

**Ready to deploy?** Not yet. The code covers the four operations and keeps each user to their own notes, but before it goes live:

- Sign-up and log-in are not included. The server only checks a JWT signed with `JWT_SECRET`, so you need an auth provider or an endpoint that issues tokens.
- Add rate limiting, CORS rules for your front end, and security headers (for example with `helmet`).
- Replace the start-up `CREATE TABLE` with a proper migration tool.
- Add tests for the ownership checks (one user must not read or change another user's note).
- Set up logging, health checks and database backups on your host.
