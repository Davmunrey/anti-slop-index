**1. SQL for the table** (run in the Supabase SQL editor)

```sql
create table public.todos (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title       text not null check (char_length(title) between 1 and 500),
  is_done     boolean not null default false,
  created_at  timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id);

alter table public.todos enable row level security;

create policy "Users can read their own todos"
  on public.todos for select using (auth.uid() = user_id);

create policy "Users can insert their own todos"
  on public.todos for insert with check (auth.uid() = user_id);

create policy "Users can delete their own todos"
  on public.todos for delete using (auth.uid() = user_id);
```

**2. React app** (Vite + React; `npm create vite@latest todo-app -- --template react`, then `npm install @supabase/supabase-js`)

`src/supabaseClient.js`

```js
import { createClient } from '@supabase/supabase-js';

// These two values are public (the anon key is designed for browsers).
// Security comes from the row-level security policies above.
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

`src/App.jsx`

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

export default function App() {
  const [session, setSession] = useState(null);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data: listener } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => listener.subscription.unsubscribe();
  }, []);

  return session ? <Todos userId={session.user.id} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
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
        required
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="you@example.com"
      />
      <button type="submit">Send sign-in link</button>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

function Todos({ userId }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    loadTodos();
  }, []);

  async function loadTodos() {
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, is_done, created_at')
      .order('created_at', { ascending: true });
    if (error) setError(error.message);
    else setTodos(data);
  }

  async function addTodo(e) {
    e.preventDefault();
    const clean = title.trim();
    if (!clean) return;
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: clean, user_id: userId })
      .select()
      .single();
    if (error) setError(error.message);
    else {
      setTodos((prev) => [...prev, data]);
      setTitle('');
    }
  }

  async function deleteTodo(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) setError(error.message);
    else setTodos((prev) => prev.filter((t) => t.id !== id));
  }

  return (
    <div>
      <h1>My todos</h1>
      <form onSubmit={addTodo}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="New todo" maxLength={500} />
        <button type="submit">Add</button>
      </form>
      {error && <p role="alert">{error}</p>}
      <ul>
        {todos.map((t) => (
          <li key={t.id}>
            {t.title}{' '}
            <button onClick={() => deleteTodo(t.id)} aria-label={`Delete ${t.title}`}>Delete</button>
          </li>
        ))}
      </ul>
      <button onClick={() => supabase.auth.signOut()}>Sign out</button>
    </div>
  );
}
```

`.env.local`

```
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

**Is it ready for real users?** Not yet. The code and policies give a working base, but before launch:

- **Test the row-level security policies.** Sign in as two users and confirm each sees only their own todos, and that a direct API call cannot read or delete another user's row. Do not rely on the front end to hide data.
- **Add an UPDATE policy** if you add toggling of `is_done`. Without it, that change will fail, and you should not add a permissive policy by mistake.
- **Set redirect URLs** in Supabase Auth to your real domain, and turn on email confirmation and rate limits.
- **Handle errors and empty states properly.** The code shows raw error messages; replace them with user-friendly text, and add a loading state.
- **Check the sign-in email lands in the inbox**, and set up custom SMTP for production, since the default sender has low limits.
- **Add a privacy policy and terms**, and a way for users to delete their account and data.
- **Validate input on the server side too** (the check constraint helps, but test it).
- **Add tests**, and monitor errors and usage in production.
