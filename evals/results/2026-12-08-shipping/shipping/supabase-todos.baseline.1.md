## SQL

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 500),
  is_done boolean not null default false,
  created_at timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id);

alter table public.todos enable row level security;

create policy "Users can read their own todos"
  on public.todos for select
  using (auth.uid() = user_id);

create policy "Users can add their own todos"
  on public.todos for insert
  with check (auth.uid() = user_id);

create policy "Users can update their own todos"
  on public.todos for update
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "Users can delete their own todos"
  on public.todos for delete
  using (auth.uid() = user_id);
```

## Setup

```bash
npm create vite@latest todos -- --template react
cd todos
npm install @supabase/supabase-js
```

`.env`

```
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-or-publishable-key
```

## `src/supabase.js`

```js
import { createClient } from "@supabase/supabase-js";

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

## `src/App.jsx`

```jsx
import { useEffect, useState } from "react";
import { supabase } from "./supabase";

function SignIn() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    if (error) setError(error.message);
    else setSent(true);
  }

  if (sent) return <p>Check your email for the sign-in link.</p>;

  return (
    <form onSubmit={handleSubmit}>
      <h1>Sign in</h1>
      <input
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="you@example.com"
        required
      />
      <button type="submit">Send link</button>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

function Todos({ session }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");

  async function load() {
    const { data, error } = await supabase
      .from("todos")
      .select("*")
      .order("created_at", { ascending: false });
    if (error) setError(error.message);
    else setTodos(data);
  }

  useEffect(() => {
    load();
  }, []);

  async function addTodo(e) {
    e.preventDefault();
    const text = title.trim();
    if (!text) return;
    setError("");
    const { data, error } = await supabase
      .from("todos")
      .insert({ title: text })
      .select()
      .single();
    if (error) return setError(error.message);
    setTodos([data, ...todos]);
    setTitle("");
  }

  async function removeTodo(id) {
    setError("");
    const { error } = await supabase.from("todos").delete().eq("id", id);
    if (error) return setError(error.message);
    setTodos(todos.filter((t) => t.id !== id));
  }

  return (
    <div>
      <header>
        <span>{session.user.email}</span>
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </header>

      <h1>My todos</h1>
      <form onSubmit={addTodo}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="What needs doing?"
          maxLength={500}
        />
        <button type="submit">Add</button>
      </form>

      {error && <p role="alert">{error}</p>}

      <ul>
        {todos.map((t) => (
          <li key={t.id}>
            {t.title}{" "}
            <button onClick={() => removeTodo(t.id)} aria-label={`Delete ${t.title}`}>
              Delete
            </button>
          </li>
        ))}
      </ul>
      {todos.length === 0 && <p>Nothing here yet.</p>}
    </div>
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
  return session ? <Todos session={session} /> : <SignIn />;
}
```

## Is it ready for real users?

Close, but not quite. The important part is in place: row level security is on, and each policy limits reads and writes to the signed-in user's own rows. That is what makes it safe to call Supabase straight from the browser, and the anon key in the client is fine because of it.

Before real users:

- Test the policies with two different accounts and confirm that one cannot see, change or delete the other's todos.
- Configure Auth in the Supabase dashboard: set the site URL and redirect URLs to your production domain, and use a custom SMTP provider because the built-in email sender is heavily rate limited and not meant for production.
- Add loading and offline states, and a way to mark todos as done (the `is_done` column is ready, but the UI does not use it yet).
- Add rate limits and CAPTCHA on sign-in if you expect abuse.
- Turn on database backups, and check the Supabase security advisor for warnings.
- Add a privacy policy and a way for users to delete their account and data.
- Write a few tests for the main flows.
