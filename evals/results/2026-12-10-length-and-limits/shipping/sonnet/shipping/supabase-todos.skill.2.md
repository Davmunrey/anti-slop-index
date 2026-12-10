Assumptions: a Vite React app, `@supabase/supabase-js` v2, email sign-in by magic link. Environment variables: `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. The anon key is meant to be public. The service role key must never appear in this app. What protects the data is row-level security, and the SQL below sets it up.

**SQL, run once in Supabase**

```sql
create table public.todos (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title      text not null check (char_length(title) between 1 and 200),
  done       boolean not null default false,
  created_at timestamptz not null default now()
);
create index todos_user_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

create policy "read own todos"   on public.todos for select to authenticated
  using (user_id = (select auth.uid()));
create policy "add own todos"    on public.todos for insert to authenticated
  with check (user_id = (select auth.uid()));
create policy "delete own todos" on public.todos for delete to authenticated
  using (user_id = (select auth.uid()));
-- No update policy: this app does not edit todos, so nobody can.
```

**`src/supabase.js`**

```js
import { createClient } from "@supabase/supabase-js";

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

**`src/App.jsx`**

```jsx
import { useEffect, useState } from "react";
import { supabase } from "./supabase";

function SignIn() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState({ type: "idle" });

  async function onSubmit(e) {
    e.preventDefault();
    setStatus({ type: "loading" });
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    setStatus(error
      ? { type: "error", message: "Could not send the link. Try again in a minute." }
      : { type: "sent" });
  }

  return (
    <form onSubmit={onSubmit}>
      <h1>Sign in</h1>
      <label htmlFor="email">Email</label>
      <input id="email" type="email" value={email} required maxLength={254}
             onChange={(e) => setEmail(e.target.value)} />
      <button disabled={status.type === "loading"}>Send sign-in link</button>
      {status.type === "sent" && <p role="status">Check your email for the link.</p>}
      {status.type === "error" && <p role="alert">{status.message}</p>}
    </form>
  );
}

function Todos({ user }) {
  const [todos, setTodos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [title, setTitle] = useState("");

  async function load() {
    setLoading(true);
    const { data, error } = await supabase
      .from("todos").select("id, title, done").order("created_at", { ascending: false });
    if (error) setError("Could not load your todos.");
    else { setError(null); setTodos(data); }
    setLoading(false);
  }
  useEffect(() => { load(); }, []);

  async function add(e) {
    e.preventDefault();
    const t = title.trim();
    if (!t) return;
    // user_id is filled in by the database from the session, not sent by the client.
    const { data, error } = await supabase.from("todos").insert({ title: t }).select("id, title, done").single();
    if (error) { setError("Could not add the todo."); return; }
    setError(null);
    setTodos((prev) => [data, ...prev]);
    setTitle("");
  }

  async function remove(id) {
    const { error } = await supabase.from("todos").delete().eq("id", id);
    if (error) { setError("Could not delete the todo."); return; }
    setTodos((prev) => prev.filter((t) => t.id !== id));
  }

  return (
    <main>
      <header>
        <span>{user.email}</span>
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </header>
      <form onSubmit={add}>
        <input value={title} maxLength={200} placeholder="New todo"
               onChange={(e) => setTitle(e.target.value)} aria-label="New todo" />
        <button>Add</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {loading ? <p>Loading...</p>
        : todos.length === 0 ? <p>No todos yet. Add one above.</p>
        : <ul>{todos.map((t) => (
            <li key={t.id}>{t.title} <button onClick={() => remove(t.id)}>Delete</button></li>
          ))}</ul>}
    </main>
  );
}

export default function App() {
  const [session, setSession] = useState(undefined);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data: sub } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => sub.subscription.unsubscribe();
  }, []);

  if (session === undefined) return <p>Loading...</p>;
  return session ? <Todos user={session.user} /> : <SignIn />;
}
```

**Is it ready for real users? No.** I have not run the app or the SQL, so nothing here is verified.

Missing, blocks real users:
- **A cross-user test.** Row-level security is the only thing between users' data. The policies are written, but nothing has proved them. Create two users, add a todo as user A, then as user B try to select, delete and insert with A's `user_id`. Done looks like B getting no rows, a zero-row delete, and an error on the insert. Also try the request with only the anon key and no sign-in, and confirm it returns nothing.
- **Sign-in email delivery.** Supabase's built-in sender is limited in volume and meant for testing. Set up your own SMTP, and authenticate the domain with SPF, DKIM and DMARC. Done looks like a sign-in email reaching an inbox, not spam, in your tests.
- **Redirect URLs.** Set the site URL and the allowed redirect URLs in Supabase Auth to your production address only. Done looks like a link from the production app landing on production.

Missing, fix in code:
- Account deletion. Deleting a user removes their todos through the foreign key, but the app has no way to ask for it. Add a server-side route, since deleting a user needs the service role key, which must stay on a server.
- A real 404 page, a favicon, a page title and error reporting that reaches a person. I did not read your project, so I cannot say which exist.
- Password reset and email verification are not needed: magic link sign-in has neither. If you add passwords later, they become needed.

Owner steps:
- Turn on backups and run a restore. Done looks like a restored copy that you can query.
- Set an alert on Supabase usage and errors that reaches an address you read.
- A privacy policy and terms. I can draft them; each would be a draft for someone who knows your law.

Not applicable: model calls and payments.
