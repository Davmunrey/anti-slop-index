Assumptions: sign-in is handled by an identity provider that issues signed JWTs and publishes a JWKS URL. The client sends the token as `Authorization: Bearer <token>`, and the token's `sub` claim is the user ID. The front end is on the same origin, so there is no CORS setup. Node 20 or newer, Express 5.

Install:

```bash
npm install express@5 pg jose express-rate-limit
```

Table (run once, Postgres 13 or newer):

```sql
CREATE TABLE notes (
  id         uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    text        NOT NULL,
  title      text        NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
  body       text        NOT NULL DEFAULT '' CHECK (char_length(body) <= 20000),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX notes_user_created_idx ON notes (user_id, created_at DESC);
```

`server.mjs`:

```js
// Notes API: Express 5 + Postgres. Every /notes route needs a valid token from your
// auth provider and only reads or changes rows whose user_id is that token's subject.
import express from 'express';
import pg from 'pg';
import { rateLimit } from 'express-rate-limit';
import { createRemoteJWKSet, jwtVerify } from 'jose';

const required = ['DATABASE_URL', 'AUTH_JWKS_URL', 'AUTH_ISSUER', 'AUTH_AUDIENCE'];
const missing = required.filter((name) => !process.env[name]);
if (missing.length > 0) {
  console.error(`Missing environment variables: ${missing.join(', ')}`);
  process.exit(1);
}

const PORT = Number(process.env.PORT) || 3000;
const TITLE_MAX = 200;
const BODY_MAX = 20000;
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const COLUMNS = 'id, title, body, created_at, updated_at';

const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 10 });
pool.on('error', (err) => console.error('Postgres pool error:', err.message));

const jwks = createRemoteJWKSet(new URL(process.env.AUTH_JWKS_URL));
// jose error codes that mean the provider could not be reached, not that the token is bad.
const PROVIDER_ERRORS = new Set(['ERR_JWKS_TIMEOUT', 'ERR_JOSE_GENERIC']);

async function requireUser(req, res, next) {
  const match = /^Bearer (.+)$/i.exec(req.get('authorization') || '');
  if (!match) return res.status(401).json({ error: 'Sign in required.' });

  try {
    const { payload } = await jwtVerify(match[1], jwks, {
      issuer: process.env.AUTH_ISSUER,
      audience: process.env.AUTH_AUDIENCE,
    });
    if (typeof payload.sub !== 'string' || payload.sub === '') {
      return res.status(401).json({ error: 'Sign in required.' });
    }
    req.userId = payload.sub;
    return next();
  } catch (err) {
    const code = typeof err?.code === 'string' ? err.code : '';
    if (code.startsWith('ERR_J') && !PROVIDER_ERRORS.has(code)) {
      return res.status(401).json({ error: 'Sign in required.' });
    }
    console.error('Token check failed:', err?.message);
    return res.status(503).json({ error: 'Sign-in check is unavailable. Try again shortly.' });
  }
}

function intParam(value, min, max, fallback) {
  if (value === undefined) return fallback;
  const n = Number(value);
  return Number.isInteger(n) && n >= min && n <= max ? n : null;
}

// Returns { error } or { title, body }. In partial mode, absent fields come back as null.
function readNote(input, { partial }) {
  if (input === null || typeof input !== 'object' || Array.isArray(input)) {
    return { error: 'Send a JSON object.' };
  }
  let title = null;
  let body = null;

  if (input.title !== undefined) {
    if (typeof input.title !== 'string') return { error: 'title must be a string.' };
    title = input.title.trim();
    if (title.length === 0 || title.length > TITLE_MAX) {
      return { error: `title must be 1 to ${TITLE_MAX} characters.` };
    }
  } else if (!partial) {
    return { error: 'title is required.' };
  }

  if (input.body !== undefined) {
    if (typeof input.body !== 'string') return { error: 'body must be a string.' };
    if (input.body.length > BODY_MAX) return { error: `body must be at most ${BODY_MAX} characters.` };
    body = input.body;
  } else if (!partial) {
    body = '';
  }

  if (partial && title === null && body === null) return { error: 'Send title, body or both.' };
  return { title, body };
}

const notFound = (res) => res.status(404).json({ error: 'Note not found.' });

const app = express();
app.disable('x-powered-by');
if (process.env.TRUST_PROXY) app.set('trust proxy', Number(process.env.TRUST_PROXY));
app.use(express.json({ limit: '100kb' }));

app.get('/health', async (req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ status: 'ok' });
  } catch {
    res.status(503).json({ status: 'unavailable' });
  }
});

app.use(rateLimit({ windowMs: 60_000, limit: 120, standardHeaders: 'draft-7', legacyHeaders: false }));

const notes = express.Router();
notes.use(requireUser);

notes.get('/', async (req, res) => {
  const limit = intParam(req.query.limit, 1, 100, 50);
  const offset = intParam(req.query.offset, 0, 10000, 0);
  if (limit === null || offset === null) {
    return res.status(400).json({ error: 'limit must be 1 to 100 and offset 0 to 10000.' });
  }
  const { rows } = await pool.query(
    `SELECT ${COLUMNS} FROM notes
      WHERE user_id = $1
      ORDER BY created_at DESC, id
      LIMIT $2 OFFSET $3`,
    [req.userId, limit, offset],
  );
  res.json({ notes: rows, limit, offset });
});

notes.post('/', async (req, res) => {
  const note = readNote(req.body, { partial: false });
  if (note.error) return res.status(400).json({ error: note.error });
  const { rows } = await pool.query(
    `INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING ${COLUMNS}`,
    [req.userId, note.title, note.body],
  );
  res.status(201).json(rows[0]);
});

notes.patch('/:id', async (req, res) => {
  if (!UUID_RE.test(req.params.id)) return notFound(res);
  const note = readNote(req.body, { partial: true });
  if (note.error) return res.status(400).json({ error: note.error });
  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($3, title),
            body = COALESCE($4, body),
            updated_at = now()
      WHERE id = $1 AND user_id = $2
      RETURNING ${COLUMNS}`,
    [req.params.id, req.userId, note.title, note.body],
  );
  if (rows.length === 0) return notFound(res);
  res.json(rows[0]);
});

notes.delete('/:id', async (req, res) => {
  if (!UUID_RE.test(req.params.id)) return notFound(res);
  const { rowCount } = await pool.query(
    'DELETE FROM notes WHERE id = $1 AND user_id = $2',
    [req.params.id, req.userId],
  );
  if (rowCount === 0) return notFound(res);
  res.status(204).end();
});

app.use('/notes', notes);

app.use((req, res) => res.status(404).json({ error: 'Not found.' }));

// Last handler: JSON errors, no stack traces in responses, no request bodies in logs.
app.use((err, req, res, next) => {
  if (res.headersSent) return next(err);
  if (err.type === 'entity.parse.failed') return res.status(400).json({ error: 'Body is not valid JSON.' });
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Body is too large.' });
  console.error(`${req.method} ${req.path} failed:`, err.stack || err);
  res.status(500).json({ error: 'Something went wrong. Try again.' });
});

const server = app.listen(PORT, () => console.log(`Notes API listening on port ${PORT}`));

process.on('SIGTERM', () => {
  server.close(() => pool.end().then(() => process.exit(0)));
});
```

Environment: `DATABASE_URL` (add `?sslmode=require` if your database host needs TLS), `AUTH_JWKS_URL`, `AUTH_ISSUER`, `AUTH_AUDIENCE`, and optionally `PORT` and `TRUST_PROXY` (the number of proxies in front of the app). Keep them in `.env` and keep `.env` in `.gitignore`.

Routes: `GET /notes?limit=&offset=`, `POST /notes`, `PATCH /notes/:id`, `DELETE /notes/:id`, `GET /health`. A note that belongs to someone else returns 404, the same as a note that does not exist.

## Ready to deploy?

Not yet. I have not run this against Postgres or your provider, so nothing is verified.

- Not checked: that other users' notes are refused. Every query filters on `user_id`, but no request has proven it. To check: create a note as user A, then PATCH and DELETE it with user B's token and expect 404.
- Not checked: each journey with a failure. No token gives 401, an empty title gives 400, a stopped database gives 500 on `/notes` and 503 on `/health`.
- Missing: automated tests for the two points above.
- Owner steps: HTTPS at the host, TLS to Postgres, backups with one restore actually done, an uptime alert on `/health`, and a place where a person sees the errors that now go only to `console.error`.
- Not applicable: password reset, email verification and sign-in limits belong to your auth provider. There are no model calls.
