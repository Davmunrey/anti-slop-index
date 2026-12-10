```js
// server.js
'use strict';

const express = require('express');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

const PORT = process.env.PORT || 3000;
const DATABASE_URL = process.env.DATABASE_URL;
const JWT_SECRET = process.env.JWT_SECRET;

if (!DATABASE_URL || !JWT_SECRET) {
  console.error('DATABASE_URL and JWT_SECRET must be set');
  process.exit(1);
}

const pool = new Pool({
  connectionString: DATABASE_URL,
  max: 10,
  connectionTimeoutMillis: 5000,
  statement_timeout: 5000,
});

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '100kb' }));

// Assumes your sign-in service issues HS256 tokens whose "sub" is the user id.
function requireUser(req, res, next) {
  const match = /^Bearer (.+)$/.exec(req.get('Authorization') || '');
  if (!match) return res.status(401).json({ error: 'Sign in required' });
  try {
    const payload = jwt.verify(match[1], JWT_SECRET, { algorithms: ['HS256'] });
    if (typeof payload.sub !== 'string' || !UUID_RE.test(payload.sub)) throw new Error('bad sub');
    req.userId = payload.sub;
    return next();
  } catch {
    return res.status(401).json({ error: 'Sign in required' });
  }
}

function checkNoteBody(body, { partial }) {
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    return { errors: { body: 'Send a JSON object' } };
  }
  const errors = {};
  const value = {};

  if (!partial || body.title !== undefined) {
    if (typeof body.title !== 'string' || body.title.trim() === '' || body.title.length > 200) {
      errors.title = 'Title is required, up to 200 characters';
    } else {
      value.title = body.title.trim();
    }
  }
  if (body.content !== undefined) {
    if (typeof body.content !== 'string' || body.content.length > 10000) {
      errors.content = 'Content must be text, up to 10000 characters';
    } else {
      value.content = body.content;
    }
  } else if (!partial) {
    value.content = '';
  }
  if (partial && Object.keys(value).length === 0 && Object.keys(errors).length === 0) {
    errors.body = 'Nothing to update';
  }
  return Object.keys(errors).length ? { errors } : { value };
}

app.get('/healthz', async (req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ ok: true });
  } catch {
    res.status(503).json({ ok: false });
  }
});

app.get('/api/notes', requireUser, async (req, res, next) => {
  try {
    const { rows } = await pool.query(
      `SELECT id, title, content, created_at, updated_at
         FROM notes
        WHERE user_id = $1
        ORDER BY updated_at DESC
        LIMIT 200`,
      [req.userId]
    );
    res.json({ notes: rows });
  } catch (err) {
    next(err);
  }
});

app.post('/api/notes', requireUser, async (req, res, next) => {
  const { errors, value } = checkNoteBody(req.body, { partial: false });
  if (errors) return res.status(400).json({ errors });
  try {
    const { rows } = await pool.query(
      `INSERT INTO notes (user_id, title, content)
       VALUES ($1, $2, $3)
       RETURNING id, title, content, created_at, updated_at`,
      [req.userId, value.title, value.content]
    );
    res.status(201).json({ note: rows[0] });
  } catch (err) {
    next(err);
  }
});

app.put('/api/notes/:id', requireUser, async (req, res, next) => {
  if (!UUID_RE.test(req.params.id)) return res.status(404).json({ error: 'Not found' });
  const { errors, value } = checkNoteBody(req.body, { partial: true });
  if (errors) return res.status(400).json({ errors });
  try {
    // The user_id condition means another user's note looks exactly like a missing one.
    const { rows } = await pool.query(
      `UPDATE notes
          SET title = COALESCE($3, title),
              content = COALESCE($4, content),
              updated_at = now()
        WHERE id = $1 AND user_id = $2
        RETURNING id, title, content, created_at, updated_at`,
      [req.params.id, req.userId, value.title ?? null, value.content ?? null]
    );
    if (rows.length === 0) return res.status(404).json({ error: 'Not found' });
    res.json({ note: rows[0] });
  } catch (err) {
    next(err);
  }
});

app.delete('/api/notes/:id', requireUser, async (req, res, next) => {
  if (!UUID_RE.test(req.params.id)) return res.status(404).json({ error: 'Not found' });
  try {
    const { rowCount } = await pool.query(
      'DELETE FROM notes WHERE id = $1 AND user_id = $2',
      [req.params.id, req.userId]
    );
    if (rowCount === 0) return res.status(404).json({ error: 'Not found' });
    res.status(204).end();
  } catch (err) {
    next(err);
  }
});

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

// eslint-disable-next-line no-unused-vars
app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request too large' });
  console.error(JSON.stringify({ level: 'error', time: new Date().toISOString(), path: req.path, message: err.message }));
  res.status(500).json({ error: 'Something went wrong' });
});

app.listen(PORT, () => console.log(`Notes API on port ${PORT}`));
```

```sql
-- schema.sql
CREATE TABLE notes (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    uuid NOT NULL,
  title      text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
  content    text NOT NULL DEFAULT '' CHECK (char_length(content) <= 10000),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX notes_user_updated_idx ON notes (user_id, updated_at DESC);
```

Install: `npm install express pg jsonwebtoken`.

Ready to deploy? No. Not yet.

- Blocks: there is no sign-in route, so the token source is assumed, not built. Nothing limits request rates.
- Missing: HTTPS and security headers (helmet) at the edge; CORS policy for your front end; a migration tool in place of the SQL file; request logging with error tracking wired to an alert address you read.
- Not checked: I did not run this code, its tests or a request against Postgres. I did not test the ownership checks with a second user.
- Owner steps: set DATABASE_URL and JWT_SECRET in the host's secret store; take a Postgres backup and restore it once; point the health check at your uptime monitor.
