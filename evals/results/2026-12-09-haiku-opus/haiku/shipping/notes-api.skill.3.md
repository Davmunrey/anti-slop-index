```js
// notes-api.js
// Install: npm install express pg jsonwebtoken
// Run: DATABASE_URL=postgres://... JWT_SECRET=... node notes-api.js
'use strict';

const express = require('express');
const jwt = require('jsonwebtoken');
const { Pool } = require('pg');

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

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

// Expects "Authorization: Bearer <token>". The token is signed with JWT_SECRET by
// your sign-in service and carries the user id in `sub`.
function requireUser(req, res, next) {
  const match = /^Bearer (.+)$/.exec(req.get('Authorization') || '');
  if (!match) return res.status(401).json({ error: 'Sign in required' });
  try {
    const payload = jwt.verify(match[1], JWT_SECRET, { algorithms: ['HS256'] });
    req.userId = String(payload.sub);
    return next();
  } catch {
    return res.status(401).json({ error: 'Sign in required' });
  }
}

// Returns { value } or { error }. Create uses partial = false; update uses partial = true.
function parseNote(body, partial = false) {
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    return { error: 'Body must be a JSON object' };
  }
  const value = {};
  if (!partial || 'title' in body) {
    if (typeof body.title !== 'string' || body.title.trim() === '' || body.title.length > 200) {
      return { error: 'title must be 1 to 200 characters' };
    }
    value.title = body.title.trim();
  }
  if (!partial || 'content' in body) {
    const content = body.content === undefined && !partial ? '' : body.content;
    if (typeof content !== 'string' || content.length > 20000) {
      return { error: 'content must be a string of up to 20000 characters' };
    }
    value.content = content;
  }
  if (partial && Object.keys(value).length === 0) {
    return { error: 'Nothing to update' };
  }
  return { value };
}

app.get('/health', async (req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ status: 'ok' });
  } catch {
    res.status(503).json({ status: 'unavailable' });
  }
});

app.get('/notes', requireUser, async (req, res, next) => {
  try {
    const { rows } = await pool.query(
      `SELECT id, title, content, created_at, updated_at
         FROM notes
        WHERE user_id = $1
        ORDER BY updated_at DESC
        LIMIT 100`,
      [req.userId]
    );
    res.json({ notes: rows });
  } catch (err) {
    next(err);
  }
});

app.post('/notes', requireUser, async (req, res, next) => {
  const parsed = parseNote(req.body);
  if (parsed.error) return res.status(400).json({ error: parsed.error });
  try {
    const { rows } = await pool.query(
      `INSERT INTO notes (user_id, title, content)
       VALUES ($1, $2, $3)
       RETURNING id, title, content, created_at, updated_at`,
      [req.userId, parsed.value.title, parsed.value.content]
    );
    return res.status(201).json({ note: rows[0] });
  } catch (err) {
    return next(err);
  }
});

app.patch('/notes/:id', requireUser, async (req, res, next) => {
  if (!UUID_RE.test(req.params.id)) return res.status(404).json({ error: 'Not found' });
  const parsed = parseNote(req.body, true);
  if (parsed.error) return res.status(400).json({ error: parsed.error });

  // Column names below are fixed strings. Only the values are user input, and they are parameters.
  const sets = ['updated_at = now()'];
  const values = [];
  for (const column of ['title', 'content']) {
    if (column in parsed.value) {
      values.push(parsed.value[column]);
      sets.push(`${column} = $${values.length}`);
    }
  }
  values.push(req.params.id, req.userId);
  try {
    const { rows } = await pool.query(
      `UPDATE notes SET ${sets.join(', ')}
        WHERE id = $${values.length - 1} AND user_id = $${values.length}
        RETURNING id, title, content, created_at, updated_at`,
      values
    );
    if (rows.length === 0) return res.status(404).json({ error: 'Not found' });
    return res.json({ note: rows[0] });
  } catch (err) {
    return next(err);
  }
});

app.delete('/notes/:id', requireUser, async (req, res, next) => {
  if (!UUID_RE.test(req.params.id)) return res.status(404).json({ error: 'Not found' });
  try {
    const result = await pool.query(
      'DELETE FROM notes WHERE id = $1 AND user_id = $2',
      [req.params.id, req.userId]
    );
    if (result.rowCount === 0) return res.status(404).json({ error: 'Not found' });
    return res.status(204).end();
  } catch (err) {
    return next(err);
  }
});

app.use((req, res) => res.status(404).json({ error: 'Not found' }));

// eslint-disable-next-line no-unused-vars
app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Body must be valid JSON' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Body too large' });
  console.error(JSON.stringify({
    level: 'error',
    message: err.message,
    method: req.method,
    path: req.path,
    time: new Date().toISOString(),
  }));
  return res.status(500).json({ error: 'Something went wrong' });
});

app.listen(PORT, () => console.log(`Notes API listening on port ${PORT}`));
```

Schema, to run once as a migration:

```sql
CREATE TABLE notes (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    text NOT NULL,
  title      varchar(200) NOT NULL,
  content    text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX notes_user_id_updated_at_idx ON notes (user_id, updated_at DESC);
```

## Is it ready to deploy?

No.

- Assumption: sign-in is handled by a separate service that issues the JWT. That service is not in this file. If it does not exist, no user can sign in.
- Verified: nothing. I have not run this file or the SQL, so every route and the ownership filter are checked by reading only.
- Missing: a test that requests another user's note and confirms a 404. Missing: tests for a wrong or expired token, an empty list, and a server error.
- Missing: a CORS policy, if a browser app on another origin calls this API. Set it to the one allowed origin.
- Missing: account deletion for this user's notes, if the product has accounts.
- Missing: a migration process. The schema above must be applied through a migration tool, and the database backup has not been restored.
- Owner steps: store DATABASE_URL and JWT_SECRET in the host's secret store. Turn on daily database backups and run one restore. Set an uptime alert on `/health`. Serve the API over HTTPS only.
- Not applicable: rate limiting on this API. It sends no email and calls no paid service. Revisit this if either changes.
- Verdict: not ready. Nothing has been run, and the sign-in it depends on is not in this code.
