## 1. SQL

Run in the Supabase SQL editor:

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 500),
  done boolean not null default false,
  created_at timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

create policy "Users can read their own todos"
  on public.todos for select
  to authenticated
  using (auth.uid() = user_id);

create policy "Users can add their own todos"
  on public.todos for insert
  to authenticated
  with check (auth.uid() = user_id);

create policy "Users can delete their own todos"
  on public.todos for delete
  to authenticated
  using (auth.uid() = user_id);
```

Row level security is what keeps users out of each other's data, because the browser talks to the database directly. I left out an update policy since you only asked for list, add and delete. Add one (with `using` and `with check` both set to `auth.uid() = user_id`) if you want to toggle `done`.

## 2. React app

Install: `npm i @supabase/supabase-js`. Put the project URL and the **anon** (publishable) key in `.env` (Vite shown):

```
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

`src/supabase.js`

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

`src/App.jsx`

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabase';

export default function App() {
  const [session, setSession] = useState(undefined); // undefined = still loading

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data: sub } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => sub.subscription.unsubscribe();
  }, []);

  if (session === undefined) return <p>Loading…</p>;
  return session ? <Todos session={session} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setStatus('');
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    setBusy(false);
    setStatus(error ? error.message : 'Check your email for the sign-in link.');
  }

  return (
    <form onSubmit={handleSubmit}>
      <h1>Sign in</h1>
      <input
        type="email"
        required
        placeholder="you@example.com"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <button disabled={busy}>{busy ? 'Sending…' : 'Email me a link'}</button>
      {status && <p>{status}</p>}
    </form>
  );
}

function Todos({ session }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');

  async function load() {
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, done, created_at')
      .order('created_at', { ascending: false });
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
    setError('');
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: text })
      .select()
      .single();
    if (error) return setError(error.message);
    setTodos((prev) => [data, ...prev]);
    setTitle('');
  }

  async function deleteTodo(id) {
    setError('');
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) return setError(error.message);
    setTodos((prev) => prev.filter((t) => t.id !== id));
  }

  return (
    <div>
      <header>
        <span>{session.user.email}</span>{' '}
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
        <button>Add</button>
      </form>

      {error && <p role="alert">{error}</p>}

      <ul>
        {todos.map((t) => (
          <li key={t.id}>
            {t.title} <button onClick={() => deleteTodo(t.id)}>Delete</button>
          </li>
        ))}
      </ul>
      {todos.length === 0 && <p>Nothing yet. Add your first todo.</p>}
    </div>
  );
}
```

The `user_id` column defaults to `auth.uid()`, so the client never sets it and cannot forge it.

## Is it ready for real users?

Close, but not yet. The core is sound: RLS is on, policies are scoped to `auth.uid()`, and only the anon key is in the browser. Before real users:

1. **Test the isolation.** Create two accounts and confirm each sees only its own todos. Also try reading and deleting the other user's rows with the Supabase client in the console. This is the one thing that must be verified, not assumed.
2. **Never ship the service role key** to the browser. Only the anon key belongs there.
3. **Configure Auth.** Set the Site URL and redirect URLs to your production domain, and set up custom SMTP. Supabase's built-in email service is heavily rate-limited and meant for testing, so magic links will fail or be delayed once you have real traffic.
4. **Check the Security Advisor** in the dashboard for tables without RLS.
5. **Add the missing pieces users expect:** toggling `done` (needs the update policy), loading and error states, and handling an expired session.
6. **Operations:** enable backups on a paid plan if the data matters, add error tracking, and add basic tests.
7. **Compliance:** a privacy policy and a way to delete an account, since you are storing emails.
