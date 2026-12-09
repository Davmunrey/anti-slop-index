Assumptions, because the request leaves them open:

- Sign-in already exists in an identity provider (Auth0, Clerk, Supabase Auth, Cognito or similar) that issues signed JWT access tokens. This server checks the token on every notes request and uses its `sub` claim as the user ID. It stores no passwords.
- Your front end sends the token as `Authorization: Bearer <token>` from the same origin, so CORS is not enabled.
- Node 20 or newer, Express 5, Postgres 13 or newer.

## server.mjs

```js
// server.mjs: notes API with Express 5 and Postgres.
//
// npm install express@5 pg jose helmet express-rate-limit
//
// Required environment variables:
//   DATABASE_URL    postgres://user:pass@host:5432/db (add ?sslmode=require for a remote database)
//   AUTH_JWKS_URL   your identity provider's JWKS endpoint
//   AUTH_ISSUER     expected "iss" claim in access tokens
//   AUTH_AUDIENCE   expected "aud" claim in access tokens
// Optional:
//   PORT            default 3000
//   TRUST_PROXY     number of proxies in front of the app (for example 1), so limits see the client IP
//
// Schema, run once as a migration:
//
//   CREATE TABLE notes (
//     id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
//     user_id    text NOT NULL,
//     title      text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
//     body       text NOT NULL DEFAULT '' CHECK (char_length(body) <= 20000),
//     created_at timestamptz NOT NULL DEFAULT now(),
//     updated_at timestamptz NOT NULL DEFAULT now()
//   );
//   CREATE INDEX notes_user_created_idx ON notes (user_id, created_at DESC);

import express from 'express';
import helmet from 'helmet';
import { rateLimit } from 'express-rate-limit';
import pg from 'pg';
import { createRemoteJWKSet, jwtVerify } from 'jose';

function requireEnv(name) {
  const value = process.env[name];
  if (!value) {
    console.error(`Missing required environment variable ${name}`);
    process.exit(1);
  }
  return value;
}

const PORT = Number(process.env.PORT) || 3000;
const AUTH_ISSUER = requireEnv('AUTH_ISSUER');
const AUTH_AUDIENCE = requireEnv('AUTH_AUDIENCE');
const JWKS = createRemoteJWKSet(new URL(requireEnv('AUTH_JWKS_URL')));

const TITLE_MAX = 200;
const BODY_MAX = 20_000;
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const pool = new pg.Pool({
  connectionString: requireEnv('DATABASE_URL'),
  max: 10,
  connectionTimeoutMillis: 5_000,
  statement_timeout: 5_000,
});
pool.on('error', (err) => console.error('Postgres pool error:', err.message));

const app = express();
if (process.env.TRUST_PROXY) app.set('trust proxy', Number(process.env.TRUST_PROXY));
app.use(helmet());

// Health check for an uptime monitor. Placed before the limiter and auth.
app.get('/healthz', async (req, res) => {
  try {
    await pool.query('SELECT 1');
    res.json({ ok: true });
  } catch {
    res.status(503).json({ ok: false });
  }
});

// Every other request: 120 a minute per client IP.
app.use(rateLimit({ windowMs: 60_000, limit: 120, standardHeaders: 'draft-7', legacyHeaders: false }));
app.use(express.json({ limit: '64kb' }));

// Writes: 30 a minute per signed-in user. Counts live in memory, per instance.
const writeLimit = rateLimit({
  windowMs: 60_000,
  limit: 30,
  keyGenerator: (req) => req.userId,
  standardHeaders: 'draft-7',
  legacyHeaders: false,
});

async function requireUser(req, res, next) {
  const match = /^Bearer (\S+)$/i.exec(req.get('authorization') ?? '');
  if (!match) return res.status(401).json({ error: 'Sign in required.' });
  try {
    const { payload } = await jwtVerify(match[1], JWKS, {
      issuer: AUTH_ISSUER,
      audience: AUTH_AUDIENCE,
    });
    if (typeof payload.sub !== 'string' || payload.sub === '') {
      return res.status(401).json({ error: 'Sign in required.' });
    }
    req.userId = payload.sub; // the only source of the user ID in this file
    return next();
  } catch (err) {
    // jose errors carry a code: the token is bad, expired or forged.
    // A JWKS timeout or a network error means the token could not be checked: a server error, not a 401.
    if (typeof err?.code === 'string' && err.code !== 'ERR_JWKS_TIMEOUT') {
      return res.status(401).json({ error: 'Sign in required.' });
    }
    return next(err);
  }
}

// Returns { errors, value }. On update (partial), only the fields sent are checked.
function readNoteFields(input, { partial }) {
  if (input === null || typeof input !== 'object' || Array.isArray(input)) {
    return { errors: ['Send a JSON object.'], value: {} };
  }
  const errors = [];
  const value = {};
  if (!partial || 'title' in input) {
    const title = typeof input.title === 'string' ? input.title.trim() : '';
    if (title === '') errors.push('title is required.');
    else if (title.length > TITLE_MAX) errors.push(`title must be ${TITLE_MAX} characters or fewer.`);
    else value.title = title;
  }
  if ('body' in input) {
    if (typeof input.body !== 'string') errors.push('body must be a string.');
    else if (input.body.length > BODY_MAX) errors.push(`body must be ${BODY_MAX} characters or fewer.`);
    else value.body = input.body;
  }
  if (partial && errors.length === 0 && Object.keys(value).length === 0) {
    errors.push('Send title, body or both.');
  }
  return { errors, value };
}

function notFound(res) {
  // Same answer for a note that does not exist and a note that belongs to someone else.
  return res.status(404).json({ error: 'Note not found.' });
}

const notes = express.Router();
notes.use(requireUser);

notes.get('/', async (req, res) => {
  const limit = Math.min(Math.max(Number.parseInt(req.query.limit, 10) || 50, 1), 100);
  const offset = Math.max(Number.parseInt(req.query.offset, 10) || 0, 0);
  const { rows } = await pool.query(
    `SELECT id, title, body, created_at, updated_at
       FROM notes
      WHERE user_id = $1
      ORDER BY created_at DESC, id
      LIMIT $2 OFFSET $3`,
    [req.userId, limit, offset],
  );
  res.json({ notes: rows, limit, offset });
});

notes.post('/', writeLimit, async (req, res) => {
  const { errors, value } = readNoteFields(req.body, { partial: false });
  if (errors.length) return res.status(400).json({ errors });
  const { rows } = await pool.query(
    `INSERT INTO notes (user_id, title, body)
     VALUES ($1, $2, $3)
     RETURNING id, title, body, created_at, updated_at`,
    [req.userId, value.title, value.body ?? ''],
  );
  res.status(201).json(rows[0]);
});

notes.get('/:id', async (req, res) => {
  if (!UUID_RE.test(req.params.id)) return notFound(res);
  const { rows } = await pool.query(
    `SELECT id, title, body, created_at, updated_at
       FROM notes
      WHERE id = $1 AND user_id = $2`,
    [req.params.id, req.userId],
  );
  if (rows.length === 0) return notFound(res);
  res.json(rows[0]);
});

notes.patch('/:id', writeLimit, async (req, res) => {
  if (!UUID_RE.test(req.params.id)) return notFound(res);
  const { errors, value } = readNoteFields(req.body, { partial: true });
  if (errors.length) return res.status(400).json({ errors });
  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($3, title),
            body = COALESCE($4, body),
            updated_at = now()
      WHERE id = $1 AND user_id = $2
      RETURNING id, title, body, created_at, updated_at`,
    [req.params.id, req.userId, value.title ?? null, value.body ?? null],
  );
  if (rows.length === 0) return notFound(res);
  res.json(rows[0]);
});

notes.delete('/:id', writeLimit, async (req, res) => {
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

// Last handler. Express 5 sends errors thrown in async handlers here.
app.use((err, req, res, next) => {
  if (res.headersSent) return next(err);
  const status = Number.isInteger(err.status) && err.status >= 400 && err.status < 500 ? err.status : 500;
  if (status === 500) {
    // Log the stack only: pg error details can contain row data, which here means note text.
    console.error(`${new Date().toISOString()} ${req.method} ${req.path} failed: ${err.stack ?? err.message}`);
    return res.status(500).json({ error: 'Something went wrong. Try again.' });
  }
  return res.status(status).json({ error: status === 413 ? 'Request body too large.' : 'Invalid request.' });
});

const server = app.listen(PORT, () => console.log(`Notes API listening on port ${PORT}`));

function shutdown(signal) {
  console.log(`${signal} received, closing`);
  server.close(() => pool.end().finally(() => process.exit(0)));
  setTimeout(() => process.exit(1), 10_000).unref();
}
process.on('SIGTERM', () => shutdown('SIGTERM'));
process.on('SIGINT', () => shutdown('SIGINT'));
```

## Is it ready to deploy?

**No.** I have not run anything. There are no tests yet, the server has not been started against Postgres, and no request has been sent with a real token.

- **Verified in the code above (read, not run):** every notes query filters on `user_id`, and that ID comes only from the verified token in `requireUser`, never from the URL or body. All SQL uses `$n` parameters. Title and body are type- and length-checked, and JSON bodies are capped at 64 KB. Secrets come from the environment. Unknown routes and failures return JSON with no stack trace, and `/healthz` checks the database. Limits: 120 requests a minute per IP and 30 writes a minute per user. These limits are kept in memory, so each instance counts separately.
- **Missing:**
  - Tests. Cover each route, plus a request with no token (expect 401), bad input (expect 400), and user B's token on user A's note (expect 404).
  - Error alerts. Errors only go to stdout. Send them to an error tracker or a log alert that someone reads.
  - Clean-up after account deletion. Nothing deletes a deleted user's notes. Run `DELETE FROM notes WHERE user_id = $1` from your provider's user-deleted event.
- **Not checked:**
  - Whether `.env` is in your `.gitignore`.
  - The routes against your real Postgres and your provider's tokens.
  - Sign-out and password reset. Both live in the identity provider, and a JWT stays valid until it expires, so keep access tokens short-lived.
- **Your steps:** put HTTPS in front of the server and use `sslmode=require` for a remote database. Set up Postgres backups and run one real restore. Add an uptime check on `/healthz` that alerts a person.
- **Not applicable:** this app makes no model calls, sends no email, takes no payments and accepts no file uploads. This file has no UI screens.

Once the tests pass, including the cross-user request, and errors reach a person, it is ready with conditions. The conditions are the three owner steps.
