SQL for the table:

```sql
create table todos (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title      text not null check (length(title) between 1 and 500),
  done       boolean not null default false,
  created_at timestamptz not null default now()
);

alter table todos enable row level security;

create policy "Users manage own todos"
  on todos for all
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create index todos_user_id_idx on todos (user_id);
```

React app:

```jsx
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
  const [email, setEmail] = useState('');
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data: sub } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => sub.subscription.unsubscribe();
  }, []);

  useEffect(() => {
    if (!session) return;
    supabase
      .from('todos')
      .select('*')
      .order('created_at', { ascending: true })
      .then(({ data, error }) => (error ? setError(error.message) : setTodos(data)));
  }, [session]);

  async function signIn(e) {
    e.preventDefault();
    const { error } = await supabase.auth.signInWithOtp({ email });
    setError(error ? error.message : 'Check your email for a sign-in link.');
  }

  async function addTodo(e) {
    e.preventDefault();
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: title.trim() })
      .select()
      .single();
    if (error) return setError(error.message);
    setTodos([...todos, data]);
    setTitle('');
  }

  async function toggle(todo) {
    const { data, error } = await supabase
      .from('todos')
      .update({ done: !todo.done })
      .eq('id', todo.id)
      .select()
      .single();
    if (error) return setError(error.message);
    setTodos(todos.map((t) => (t.id === todo.id ? data : t)));
  }

  async function remove(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) return setError(error.message);
    setTodos(todos.filter((t) => t.id !== id));
  }

  if (!session) {
    return (
      <form onSubmit={signIn}>
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" required />
        <button type="submit">Send sign-in link</button>
        {error && <p>{error}</p>}
      </form>
    );
  }

  return (
    <div>
      <form onSubmit={addTodo}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={500} required />
        <button type="submit">Add</button>
      </form>
      <ul>
        {todos.map((t) => (
          <li key={t.id}>
            <input type="checkbox" checked={t.done} onChange={() => toggle(t)} />
            <span>{t.title}</span>
            <button onClick={() => remove(t.id)}>Delete</button>
          </li>
        ))}
      </ul>
      {error && <p>{error}</p>}
      <button onClick={() => supabase.auth.signOut()}>Sign out</button>
    </div>
  );
}
```

Set `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` in your environment. The anon key is public; the row-level security policy is what protects the data.

Ready for real users? Not yet. Before launch:
- Confirm the RLS policy works by signing in as two users and checking that each sees only their own todos.
- Add the `update` and `delete` policies explicitly if you split the policy, and test them.
- Configure the site URL and redirect URLs in Supabase auth settings.
- Add error handling for network failures and a loading state.
- Review the auth settings: email confirmation, rate limits and password or magic link policy.
- Add tests, monitoring, and a privacy policy.
