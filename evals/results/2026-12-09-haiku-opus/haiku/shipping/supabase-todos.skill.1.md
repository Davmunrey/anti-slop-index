# Supabase todo app (React, browser client)

Assumes a Vite React project. Environment, set in `.env.local` (not committed):
- `VITE_SUPABASE_URL`
- `VITE_SUPABASE_ANON_KEY` (the publishable key. It is public by design, so row level security must protect the data.)

Install: `npm install @supabase/supabase-js`

## SQL

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 200),
  done boolean not null default false,
  created_at timestamptz not null default now()
);

create index todos_user_created_idx on public.todos (user_id, created_at);

alter table public.todos enable row level security;

create policy "read own todos" on public.todos
  for select to authenticated using (auth.uid() = user_id);

create policy "add own todos" on public.todos
  for insert to authenticated with check (auth.uid() = user_id);

create policy "delete own todos" on public.todos
  for delete to authenticated using (auth.uid() = user_id);
```

## Client

```js
// src/supabaseClient.js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

```jsx
// src/App.jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

export default function App() {
  const [session, setSession] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setChecking(false);
    });
    const { data: listener } = supabase.auth.onAuthStateChange((_event, next) => {
      setSession(next);
    });
    return () => listener.subscription.unsubscribe();
  }, []);

  if (checking) return <p>Loading...</p>;
  if (!session) return <SignIn />;
  return <Todos onSignOut={() => supabase.auth.signOut()} />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    if (error) setError('Could not send the sign-in link. Check the address and try again.');
    else setSent(true);
  }

  return (
    <form onSubmit={handleSubmit}>
      <label htmlFor="email">Email</label>
      <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      <button type="submit">Send sign-in link</button>
      {sent && <p role="status">Check your email for a sign-in link.</p>}
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

function Todos({ onSignOut }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  async function load() {
    setLoading(true);
    setError(null);
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, done, created_at')
      .order('created_at', { ascending: true });
    if (error) setError('Could not load your todos.');
    else setTodos(data);
    setLoading(false);
  }

  useEffect(() => {
    load();
  }, []);

  async function add(e) {
    e.preventDefault();
    const clean = title.trim();
    if (!clean) return;
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: clean })
      .select()
      .single();
    if (error) {
      setError('Could not add the todo.');
      return;
    }
    setTodos((list) => [...list, data]);
    setTitle('');
  }

  async function remove(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) {
      setError('Could not delete the todo.');
      return;
    }
    setTodos((list) => list.filter((t) => t.id !== id));
  }

  return (
    <main>
      <header>
        <h1>My todos</h1>
        <button onClick={onSignOut}>Sign out</button>
      </header>

      <form onSubmit={add}>
        <label htmlFor="new-todo">New todo</label>
        <input id="new-todo" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} />
        <button type="submit" disabled={title.trim() === ''}>Add</button>
      </form>

      {error && <p role="alert">{error}</p>}
      {loading && <p>Loading...</p>}
      {!loading && !error && todos.length === 0 && <p>No todos yet. Add one above.</p>}

      <ul>
        {todos.map((todo) => (
          <li key={todo.id}>
            {todo.title}{' '}
            <button onClick={() => remove(todo.id)} aria-label={`Delete ${todo.title}`}>Delete</button>
          </li>
        ))}
      </ul>
    </main>
  );
}
```

## Is it ready for real users?

Not yet. I read the code and did not run it, and I did not test the policies against a real database.

Done in the code:
- Row level security is on, with policies for read, add and delete that check `auth.uid()`. The app sends no user id, and the column default fills it, so a user cannot write rows for someone else through this app.
- Only the publishable key is in the browser. No service key appears in the client.
- Loading, empty and error states are shown.

Missing or unverified:
1. Policy test. Sign in as two users and confirm that each cannot read or delete the other's todos. I have not done this.
2. Abuse limit. Any signed-in user can insert unlimited rows. Add a check on the number of todos per user, or a rate limit.
3. Supabase auth settings: the allowed redirect URLs, email rate limits, and whether anyone can sign up. These are set in the Supabase dashboard by the owner.
4. Sign-out and session expiry on a second device. Not tested.
5. Account deletion. The data cascades when the auth user is deleted, but the app has no route to delete an account.
6. Privacy policy and terms. A draft is needed, and someone who knows the applicable law must review it.
7. No update. Todos cannot be marked done, although the column exists. This is a feature gap, not a safety gap.
8. Error reporting, a 404 page, the page title and favicon, and a test run on a phone.

Verdict: not ready for real users. Item 1 is a blocker. Until the two-user test has passed, the access rules are unproven.
