# Notes API (Express and Postgres)

Install: `npm install express pg jsonwebtoken helmet express-rate-limit`
Environment: `DATABASE_URL`, `JWT_SECRET`, `PORT` (optional)

```js
// server.js
const express = require('express');
const { Pool } = require('pg');
const jwt = require('jsonwebtoken');
const helmet = require('helmet');
const rateLimit = require('express-rate-limit');

const { DATABASE_URL, JWT_SECRET, PORT = 3000 } = process.env;
if (!DATABASE_URL || !JWT_SECRET) {
  throw new Error('DATABASE_URL and JWT_SECRET must be set');
}

const pool = new Pool({ connectionString: DATABASE_URL, max: 10, statement_timeout: 5000 });
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const app = express();
app.disable('x-powered-by');
app.use(helmet());
app.use(express.json({ limit: '100kb' }));
app.use('/notes', rateLimit({ windowMs: 60 * 1000, limit: 120, standardHeaders: true, legacyHeaders: false }));

// Tokens come from your sign-in route, which is not in this file.
// They must be signed with JWT_SECRET and carry the user id (a UUID) in `sub`.
function requireUser(req, res, next) {
  const header = req.get('authorization') || '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : '';
  try {
    const payload = jwt.verify(token, JWT_SECRET, { algorithms: ['HS256'] });
    if (typeof payload.sub !== 'string' || !UUID_RE.test(payload.sub)) {
      throw new Error('bad subject');
    }
    req.userId = payload.sub;
    return next();
  } catch {
    return res.status(401).json({ error: 'Sign in required' });
  }
}

app.param('id', (req, res, next, id) => {
  if (!UUID_RE.test(id)) return res.status(404).json({ error: 'Note not found' });
  next();
});

// Returns { error } or { value }. Only known fields are kept.
function parseNote(body, partial) {
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    return { error: 'Body must be a JSON object' };
  }
  const value = {};
  if (body.title !== undefined) {
    if (typeof body.title !== 'string' || body.title.trim() === '' || body.title.length > 200) {
      return { error: 'title must be 1 to 200 characters' };
    }
    value.title = body.title.trim();
  } else if (!partial) {
    return { error: 'title is required' };
  }
  if (body.content !== undefined) {
    if (typeof body.content !== 'string' || body.content.length > 10000) {
      return { error: 'content must be a string of up to 10000 characters' };
    }
    value.content = body.content;
  }
  if (partial && Object.keys(value).length === 0) {
    return { error: 'Nothing to update' };
  }
  return { value };
}

app.get('/notes', requireUser, async (req, res, next) => {
  try {
    const { rows } = await pool.query(
      'SELECT id, title, content, created_at, updated_at FROM notes WHERE user_id = $1 ORDER BY updated_at DESC LIMIT 100',
      [req.userId]
    );
    res.json({ notes: rows });
  } catch (err) {
    next(err);
  }
});

app.post('/notes', requireUser, async (req, res, next) => {
  const parsed = parseNote(req.body, false);
  if (parsed.error) return res.status(400).json({ error: parsed.error });
  try {
    const { rows } = await pool.query(
      'INSERT INTO notes (user_id, title, content) VALUES ($1, $2, $3) RETURNING id, title, content, created_at, updated_at',
      [req.userId, parsed.value.title, parsed.value.content ?? '']
    );
    res.status(201).json({ note: rows[0] });
  } catch (err) {
    next(err);
  }
});

app.patch('/notes/:id', requireUser, async (req, res, next) => {
  const parsed = parseNote(req.body, true);
  if (parsed.error) return res.status(400).json({ error: parsed.error });

  // Column names come from this fixed list, never from the request.
  const values = [req.userId, req.params.id];
  const sets = [];
  for (const column of ['title', 'content']) {
    if (column in parsed.value) {
      values.push(parsed.value[column]);
      sets.push(`${column} = $${values.length}`);
    }
  }
  sets.push('updated_at = now()');

  try {
    const { rows } = await pool.query(
      `UPDATE notes SET ${sets.join(', ')} WHERE user_id = $1 AND id = $2
       RETURNING id, title, content, created_at, updated_at`,
      values
    );
    if (rows.length === 0) return res.status(404).json({ error: 'Note not found' });
    res.json({ note: rows[0] });
  } catch (err) {
    next(err);
  }
});

app.delete('/notes/:id', requireUser, async (req, res, next) => {
  try {
    const { rowCount } = await pool.query(
      'DELETE FROM notes WHERE user_id = $1 AND id = $2',
      [req.userId, req.params.id]
    );
    if (rowCount === 0) return res.status(404).json({ error: 'Note not found' });
    res.status(204).end();
  } catch (err) {
    next(err);
  }
});

app.get('/healthz', async (req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ ok: true });
  } catch {
    res.status(503).json({ ok: false });
  }
});

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') {
    return res.status(400).json({ error: 'Body must be valid JSON' });
  }
  console.error('request failed', req.method, req.path, err.code || err.name);
  res.status(500).json({ error: 'Something went wrong' });
});

const server = app.listen(PORT, () => console.log(`Notes API on port ${PORT}`));

function shutdown() {
  server.close(() => pool.end().then(() => process.exit(0)));
}
process.on('SIGTERM', shutdown);
```

Schema, run once in Postgres:

```sql
CREATE TABLE notes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL,
  title text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
  content text NOT NULL DEFAULT '' CHECK (char_length(content) <= 10000),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX notes_user_updated_idx ON notes (user_id, updated_at DESC);
```

## Is it ready to deploy?

No. I read the code but did not run it or send any requests.

Verified by reading the code:
- Every read, update and delete filters on `user_id` taken from the verified token. A note that belongs to another user returns 404, so the request is refused.
- Queries are parameterised. The only string built into SQL is the fixed column list in PATCH.
- Input is checked on the server. Error responses carry no stack trace.
- Secrets are read from the environment. None are in the code.

Missing:
- Sign-in and token issue. This file only verifies tokens.
- Logout. A JWT stays valid until it expires, so the server cannot end it early. Use server-side sessions if logout must end access at once.
- Pagination. The list is capped at 100 notes with no way to fetch the rest.
- Rate limits are per process. Use a shared store if you run several instances.
- Migrations. The schema is a manual SQL step.
- Tests, CORS settings for the browser origin, error reporting, and a tested database backup.
- HTTPS at the host, and `JWT_SECRET` set in the host's secret store.

Verdict: not ready to deploy. The sign-in route is missing, and nothing has been run.
