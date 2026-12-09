Below is a React todo app that talks to Supabase from the browser, with the table SQL first. Sign-in uses an email magic link, so the app never handles a password.

**SQL (run in the Supabase SQL editor):**

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 500),
  done boolean not null default false,
  created_at timestamptz not null default now()
);

create index todos_user_created_idx on public.todos (user_id, created_at);

alter table public.todos enable row level security;

create policy "Users read own todos" on public.todos
  for select to authenticated using (auth.uid() = user_id);
create policy "Users add own todos" on public.todos
  for insert to authenticated with check (auth.uid() = user_id);
create policy "Users delete own todos" on public.todos
  for delete to authenticated using (auth.uid() = user_id);
```

**`src/supabaseClient.js`**

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

**`src/App.jsx`**

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

export default function App() {
  const [session, setSession] = useState(null);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setChecked(true);
    });
    const { data: sub } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => sub.subscription.unsubscribe();
  }, []);

  if (!checked) return <p>Loading...</p>;
  return session ? <Todos user={session.user} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    setStatus(error ? error.message : 'Check your email for the sign-in link.');
  }

  return (
    <form onSubmit={handleSubmit}>
      <h1>Sign in</h1>
      <input
        type="email"
        required
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="you@example.com"
      />
      <button type="submit">Send sign-in link</button>
      {status && <p role="status">{status}</p>}
    </form>
  );
}

function Todos({ user }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    load();
  }, []);

  async function load() {
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, done, created_at')
      .order('created_at', { ascending: true });
    if (error) setError(error.message);
    else setTodos(data);
  }

  async function addTodo(e) {
    e.preventDefault();
    const clean = title.trim();
    if (!clean) return;
    // user_id is filled in by the database default (auth.uid()) and checked by RLS.
    const { error } = await supabase.from('todos').insert({ title: clean });
    if (error) return setError(error.message);
    setTitle('');
    load();
  }

  async function deleteTodo(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) return setError(error.message);
    setTodos((list) => list.filter((t) => t.id !== id));
  }

  return (
    <main>
      <h1>My todos</h1>
      <p>
        Signed in as {user.email}{' '}
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </p>
      <form onSubmit={addTodo}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={500}
          placeholder="What needs doing?"
        />
        <button type="submit">Add</button>
      </form>
      {error && <p role="alert">{error}</p>}
      <ul>
        {todos.map((t) => (
          <li key={t.id}>
            {t.title}{' '}
            <button onClick={() => deleteTodo(t.id)}>Delete</button>
          </li>
        ))}
      </ul>
    </main>
  );
}
```

Create the project with `npm create vite@latest todo -- --template react`, then `npm i @supabase/supabase-js`. Put `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` in `.env.local`. The anon key is meant to be public, because the row-level security policies do the protecting. Add the site URL and redirect URL under Supabase Authentication settings.

**Is it ready for real users? No.** The row-level security policies are the important part, and they are in place. But the app is a working prototype. Before real users:
- Test the policies. Sign in as two users and confirm that each one cannot read, add or delete the other's todos. Do this through the API as well as the UI.
- Add an update path, or drop `done` from the schema if you do not need it. The `done` column exists but the UI does not use it yet.
- Handle errors properly: failed loads, a lost connection during add or delete, and a delete that fails after the list has been updated optimistically.
- Set redirect URLs and email templates for production, and check that sign-in emails do not land in spam.
- Add rate limits on sign-in emails and a privacy notice that covers what is stored.
- Add tests, and a backup and restore check for the database.
