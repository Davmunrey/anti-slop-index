I assumed the sign-in service is separate and issues an HS256 JWT whose `sub` is the user's UUID. The notes API only verifies that token.

```js
// notes-api.js
// package.json: express@^5, pg, jsonwebtoken
'use strict';

const express = require('express');
const { Pool } = require('pg');
const jwt = require('jsonwebtoken');

const { DATABASE_URL, JWT_SECRET } = process.env;
const PORT = Number(process.env.PORT) || 3000;

if (!DATABASE_URL || !JWT_SECRET) {
  console.error('DATABASE_URL and JWT_SECRET must be set');
  process.exit(1);
}

const pool = new Pool({
  connectionString: DATABASE_URL,
  max: 10,
  connectionTimeoutMillis: 5000,
  idleTimeoutMillis: 30000,
});

const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '100kb' }));

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function requireUser(req, res, next) {
  const header = req.get('authorization') || '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : '';
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    if (typeof payload.sub !== 'string' || !UUID.test(payload.sub)) {
      return res.status(401).json({ error: 'Sign in required' });
    }
    req.userId = payload.sub;
    return next();
  } catch {
    return res.status(401).json({ error: 'Sign in required' });
  }
}

// Validates a note body. Partial mode is for PATCH, where missing fields are left unchanged.
function checkNote(body, { partial }) {
  if (typeof body !== 'object' || body === null || Array.isArray(body)) {
    return { error: 'Send a JSON object' };
  }
  const value = {};
  if (body.title !== undefined || !partial) {
    if (typeof body.title !== 'string' || body.title.trim() === '' || body.title.length > 200) {
      return { error: 'title must be 1 to 200 characters' };
    }
    value.title = body.title.trim();
  }
  if (body.content !== undefined) {
    if (typeof body.content !== 'string' || body.content.length > 10000) {
      return { error: 'content must be text up to 10000 characters' };
    }
    value.content = body.content;
  } else if (!partial) {
    value.content = '';
  }
  return { value };
}

app.get('/health', async (req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ ok: true });
  } catch {
    res.status(503).json({ ok: false });
  }
});

app.get('/notes', requireUser, async (req, res) => {
  const { rows } = await pool.query(
    `SELECT id, title, content, created_at, updated_at
       FROM notes
      WHERE user_id = $1
      ORDER BY updated_at DESC
      LIMIT 100`,
    [req.userId]
  );
  res.json(rows);
});

app.post('/notes', requireUser, async (req, res) => {
  const checked = checkNote(req.body, { partial: false });
  if (checked.error) return res.status(400).json({ error: checked.error });
  const { rows } = await pool.query(
    `INSERT INTO notes (user_id, title, content)
     VALUES ($1, $2, $3)
     RETURNING id, title, content, created_at, updated_at`,
    [req.userId, checked.value.title, checked.value.content]
  );
  res.status(201).json(rows[0]);
});

app.patch('/notes/:id', requireUser, async (req, res) => {
  if (!UUID.test(req.params.id)) return res.status(404).json({ error: 'Note not found' });
  const checked = checkNote(req.body, { partial: true });
  if (checked.error) return res.status(400).json({ error: checked.error });
  if (Object.keys(checked.value).length === 0) {
    return res.status(400).json({ error: 'Nothing to update' });
  }
  // The user_id condition means another user's note is reported as not found.
  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($3, title),
            content = COALESCE($4, content),
            updated_at = now()
      WHERE id = $1 AND user_id = $2
      RETURNING id, title, content, created_at, updated_at`,
    [req.params.id, req.userId, checked.value.title ?? null, checked.value.content ?? null]
  );
  if (rows.length === 0) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
});

app.delete('/notes/:id', requireUser, async (req, res) => {
  if (!UUID.test(req.params.id)) return res.status(404).json({ error: 'Note not found' });
  const { rowCount } = await pool.query(
    'DELETE FROM notes WHERE id = $1 AND user_id = $2',
    [req.params.id, req.userId]
  );
  if (rowCount === 0) return res.status(404).json({ error: 'Note not found' });
  res.status(204).end();
});

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Invalid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Request too large' });
  console.error(JSON.stringify({ level: 'error', route: req.path, name: err.name, code: err.code ?? null }));
  res.status(500).json({ error: 'Something went wrong' });
});

const server = app.listen(PORT, () => {
  console.log(JSON.stringify({ level: 'info', msg: 'listening', port: PORT }));
});

process.on('SIGTERM', () => server.close(() => pool.end()));
```

Table:

```sql
CREATE TABLE notes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL,
  title text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
  content text NOT NULL DEFAULT '' CHECK (char_length(content) <= 10000),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX notes_user_updated ON notes (user_id, updated_at DESC);
```

**Ready to deploy?** No.

- I have not run this code, so nothing here is verified. Each route needs a test with a second user's token to confirm a 404 on another user's note.
- Sign-in is not in this file. Rate limits on sign-in and password reset belong to the sign-in service, and I have not seen that service.
- No tests, no CORS policy, and no tests of the 500 path.
- Owner steps: TLS at the host, a restored database backup, secrets set in the host's environment, and `JWT_SECRET` matched to the sign-in service.
