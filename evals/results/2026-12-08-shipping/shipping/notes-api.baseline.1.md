```js
// server.js
// npm install express pg jsonwebtoken
const express = require("express");
const { Pool } = require("pg");
const jwt = require("jsonwebtoken");

const app = express();
app.use(express.json());

const pool = new Pool({ connectionString: process.env.DATABASE_URL });
const JWT_SECRET = process.env.JWT_SECRET;

async function init() {
  await pool.query(`
    CREATE TABLE IF NOT EXISTS notes (
      id SERIAL PRIMARY KEY,
      user_id TEXT NOT NULL,
      title TEXT NOT NULL,
      body TEXT NOT NULL DEFAULT '',
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    CREATE INDEX IF NOT EXISTS notes_user_idx ON notes (user_id);
  `);
}

// Auth: expects "Authorization: Bearer <jwt>" with a "sub" claim holding the user id.
function auth(req, res, next) {
  const header = req.headers.authorization || "";
  const token = header.startsWith("Bearer ") ? header.slice(7) : null;
  if (!token) return res.status(401).json({ error: "Missing token" });
  try {
    const payload = jwt.verify(token, JWT_SECRET);
    req.userId = String(payload.sub);
    next();
  } catch {
    res.status(401).json({ error: "Invalid token" });
  }
}

app.use("/notes", auth);

app.post("/notes", async (req, res) => {
  const { title, body = "" } = req.body || {};
  if (!title || typeof title !== "string") {
    return res.status(400).json({ error: "title is required" });
  }
  const { rows } = await pool.query(
    "INSERT INTO notes (user_id, title, body) VALUES ($1, $2, $3) RETURNING *",
    [req.userId, title, body]
  );
  res.status(201).json(rows[0]);
});

app.get("/notes", async (req, res) => {
  const { rows } = await pool.query(
    "SELECT * FROM notes WHERE user_id = $1 ORDER BY updated_at DESC",
    [req.userId]
  );
  res.json(rows);
});

app.put("/notes/:id", async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id)) return res.status(400).json({ error: "Bad id" });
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
  if (!rows[0]) return res.status(404).json({ error: "Not found" });
  res.json(rows[0]);
});

app.delete("/notes/:id", async (req, res) => {
  const id = Number(req.params.id);
  if (!Number.isInteger(id)) return res.status(400).json({ error: "Bad id" });
  const { rowCount } = await pool.query(
    "DELETE FROM notes WHERE id = $1 AND user_id = $2",
    [id, req.userId]
  );
  if (!rowCount) return res.status(404).json({ error: "Not found" });
  res.status(204).end();
});

app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).json({ error: "Server error" });
});

const port = process.env.PORT || 3000;
init()
  .then(() => app.listen(port, () => console.log(`Listening on ${port}`)))
  .catch((e) => {
    console.error("Startup failed", e);
    process.exit(1);
  });
```

**Is it ready to deploy?** Not yet. It handles the notes CRUD and scopes every query to the signed-in user, but it only verifies tokens. There is no sign-up or log-in route, so you need an auth provider or your own login endpoint that issues the JWTs. Before going live, also add rate limiting, security headers (helmet), CORS settings, input length limits, a health-check route, proper migrations instead of `CREATE TABLE IF NOT EXISTS`, async error handling on the routes (Express 4 will not catch rejected promises), and tests. Make sure `JWT_SECRET` and `DATABASE_URL` are set as environment variables and that the database connection uses SSL if your host requires it.
