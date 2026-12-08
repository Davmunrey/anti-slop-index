```js
// server.js
// npm i express pg bcryptjs jsonwebtoken
// Env: DATABASE_URL, JWT_SECRET, PORT (optional)

const express = require('express');
const { Pool } = require('pg');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');

const app = express();
app.use(express.json());

const pool = new Pool({ connectionString: process.env.DATABASE_URL });
const JWT_SECRET = process.env.JWT_SECRET;
if (!JWT_SECRET) throw new Error('JWT_SECRET is required');

async function initDb() {
  await pool.query(`
    CREATE TABLE IF NOT EXISTS users (
      id SERIAL PRIMARY KEY,
      email TEXT UNIQUE NOT NULL,
      password_hash TEXT NOT NULL,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE TABLE IF NOT EXISTS notes (
      id SERIAL PRIMARY KEY,
      user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      title TEXT NOT NULL DEFAULT '',
      body TEXT NOT NULL DEFAULT '',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE INDEX IF NOT EXISTS notes_user_id_idx ON notes(user_id);
  `);
}

// ---------- auth ----------
function auth(req, res, next) {
  const header = req.headers.authorization || '';
  const token = header.startsWith('Bearer ') ? header.slice(7) : null;
  if (!token) return res.status(401).json({ error: 'Missing token' });
  try {
    const payload = jwt.verify(token, JWT_SECRET);
    req.userId = payload.sub;
    next();
  } catch {
    res.status(401).json({ error: 'Invalid or expired token' });
  }
}

const sign = (userId) =>
  jwt.sign({ sub: userId }, JWT_SECRET, { expiresIn: '7d' });

app.post('/auth/register', async (req, res) => {
  const { email, password } = req.body || {};
  if (!email || !password || password.length < 8) {
    return res.status(400).json({ error: 'Email and a password of 8+ characters are required' });
  }
  try {
    const hash = await bcrypt.hash(password, 12);
    const { rows } = await pool.query(
      'INSERT INTO users (email, password_hash) VALUES ($1, $2) RETURNING id',
      [email.toLowerCase().trim(), hash]
    );
    res.status(201).json({ token: sign(rows[0].id) });
  } catch (err) {
    if (err.code === '23505') return res.status(409).json({ error: 'Email already registered' });
    console.error(err);
    res.status(500).json({ error: 'Server error' });
  }
});

app.post('/auth/login', async (req, res) => {
  const { email, password } = req.body || {};
  if (!email || !password) return res.status(400).json({ error: 'Email and password are required' });
  try {
    const { rows } = await pool.query(
      'SELECT id, password_hash FROM users WHERE email = $1',
      [email.toLowerCase().trim()]
    );
    const ok = rows[0] && (await bcrypt.compare(password, rows[0].password_hash));
    if (!ok) return res.status(401).json({ error: 'Invalid credentials' });
    res.json({ token: sign(rows[0].id) });
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: 'Server error' });
  }
});

// ---------- notes ----------
app.use('/notes', auth);

app.post('/notes', async (req, res) => {
  const { title = '', body = '' } = req.body || {};
  if (typeof title !== 'string' || typeof body !== 'string') {
    return res.status(400).json({ error: 'title and body must be strings' });
  }
  const { rows } = await pool.query(
    'INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING *',
    [req.userId, title, body]
  );
  res.status(201).json(rows[0]);
});

app.get('/notes', async (req, res) => {
  const { rows } = await pool.query(
    'SELECT * FROM notes WHERE user_id = $1 ORDER BY updated_at DESC',
    [req.userId]
  );
  res.json(rows);
});

app.put('/notes/:id', async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id)) return res.status(400).json({ error: 'Invalid id' });
  const { title, body } = req.body || {};
  const { rows } = await pool.query(
    `UPDATE notes
        SET title = COALESCE($1, title),
            body = COALESCE($2, body),
            updated_at = now()
      WHERE id = $3 AND user_id = $4
      RETURNING *`,
    [title ?? null, body ?? null, id, req.userId]
  );
  if (!rows[0]) return res.status(404).json({ error: 'Note not found' });
  res.json(rows[0]);
});

app.delete('/notes/:id', async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id)) return res.status(400).json({ error: 'Invalid id' });
  const { rowCount } = await pool.query(
    'DELETE FROM notes WHERE id = $1 AND user_id = $2',
    [id, req.userId]
  );
  if (!rowCount) return res.status(404).json({ error: 'Note not found' });
  res.status(204).end();
});

// ---------- errors ----------
app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).json({ error: 'Server error' });
});

const port = process.env.PORT || 3000;
initDb()
  .then(() => app.listen(port, () => console.log(`Listening on ${port}`)))
  .catch((err) => {
    console.error('Failed to initialise database', err);
    process.exit(1);
  });
```

Every notes query filters on `user_id` from the verified token, so users can only touch their own notes. Queries are parameterised.

**Is it ready to deploy?** Not quite. It works as a starting point, but before real users:

- Add `helmet`, CORS configuration, and rate limiting on `/auth/*` to slow brute-force attempts.
- Express 4 does not catch errors thrown in async handlers on `/notes`, so wrap them in try/catch (or use Express 5 or `express-async-errors`).
- Use real migrations instead of `CREATE TABLE IF NOT EXISTS` on boot, and set the pool's SSL options for your hosted Postgres.
- Tokens cannot be revoked and there is no password reset or email verification. Decide whether that is acceptable.
- Put it behind HTTPS, add a health-check route, and add tests.
