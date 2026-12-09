```js
// server.js
const express = require('express');
const { Pool } = require('pg');
const jwt = require('jsonwebtoken');

const app = express();
app.use(express.json());

const pool = new Pool({ connectionString: process.env.DATABASE_URL });
const JWT_SECRET = process.env.JWT_SECRET;

// Auth: expects "Authorization: Bearer <token>" with a JWT whose payload has "sub" (user id).
function requireAuth(req, res, next) {
  const header = req.headers.authorization || '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : null;
  if (!token) return res.status(401).json({ error: 'Not signed in' });
  try {
    req.userId = jwt.verify(token, JWT_SECRET).sub;
    next();
  } catch {
    res.status(401).json({ error: 'Invalid or expired token' });
  }
}

app.post('/notes', requireAuth, async (req, res) => {
  const { title, body } = req.body;
  if (typeof title !== 'string' || !title.trim()) {
    return res.status(400).json({ error: 'title is required' });
  }
  const { rows } = await pool.query(
    'INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING id, title, body, created_at, updated_at',
    [req.userId, title.trim(), body ?? '']
  );
  res.status(201).json(rows[0]);
});

app.get('/notes', requireAuth, async (req, res) => {
  const { rows } = await pool.query(
    'SELECT id, title, body, created_at, updated_at FROM notes WHERE user_id = $1 ORDER BY updated_at DESC',
    [req.userId]
  );
  res.json(rows);
});

app.put('/notes/:id', requireAuth, async (req, res) => {
  const { title, body } = req.body;
  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($3, title), body = COALESCE($4, body), updated_at = now()
      WHERE id = $1 AND user_id = $2
      RETURNING id, title, body, created_at, updated_at`,
    [req.params.id, req.userId, title ?? null, body ?? null]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
});

app.delete('/notes/:id', requireAuth, async (req, res) => {
  const { rowCount } = await pool.query(
    'DELETE FROM notes WHERE id = $1 AND user_id = $2',
    [req.params.id, req.userId]
  );
  if (rowCount === 0) return res.status(404).json({ error: 'Note not found' });
  res.status(204).end();
});

app.listen(process.env.PORT || 3000);
```

Table for the server above:

```sql
CREATE TABLE notes (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    text NOT NULL,
  title      text NOT NULL,
  body       text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX notes_user_id_idx ON notes (user_id);
```

Install with `npm i express pg jsonwebtoken`.

Deploy readiness: not yet. Missing items: no error handling around async route handlers (a failed query will crash or hang the request; wrap them or use express 5), an invalid UUID in the URL will cause a Postgres error, there is no rate limiting or input size limit on `body`, there is no sign-up or log-in route (it assumes your existing auth issues JWTs), and there are no tests or migration tooling. Set `DATABASE_URL` and `JWT_SECRET` from the environment, and enable TLS on the database connection.
