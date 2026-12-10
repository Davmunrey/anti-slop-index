```sql
-- Run in the Supabase SQL editor.
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 200),
  done boolean not null default false,
  created_at timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id);

alter table public.todos enable row level security;

create policy "Users read own todos" on public.todos
  for select to authenticated using (auth.uid() = user_id);

create policy "Users add own todos" on public.todos
  for insert to authenticated with check (auth.uid() = user_id);

create policy "Users update own todos" on public.todos
  for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "Users delete own todos" on public.todos
  for delete to authenticated using (auth.uid() = user_id);
```

```jsx
// src/supabase.js
import { createClient } from '@supabase/supabase-js';

// The anon key is public by design. Row level security above is what protects the data.
// Never use the service_role key in the browser.
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

```jsx
// src/App.jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabase';

export default function App() {
  const [session, setSession] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setChecking(false);
    });
    const { data: listener } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => listener.subscription.unsubscribe();
  }, []);

  if (checking) return <p>Loading...</p>;
  if (!session) return <SignIn />;
  return <Todos userEmail={session.user.email} />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    setStatus('Sending...');
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    setStatus(
      error
        ? 'Could not send the sign-in email. Check the address and try again.'
        : 'Check your email for a sign-in link.'
    );
  }

  return (
    <form onSubmit={handleSubmit}>
      <h1>Sign in</h1>
      <label>
        Email
        <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <button type="submit">Send sign-in link</button>
      {status && <p role="status">{status}</p>}
    </form>
  );
}

function Todos({ userEmail }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function load() {
    setLoading(true);
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, done, created_at')
      .order('created_at', { ascending: true });
    if (error) {
      setError('Could not load your todos.');
    } else {
      setTodos(data);
      setError('');
    }
    setLoading(false);
  }

  useEffect(() => {
    load();
  }, []);

  async function handleAdd(e) {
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
    setError('');
  }

  async function handleDelete(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) {
      setError('Could not delete the todo.');
      return;
    }
    setTodos((list) => list.filter((t) => t.id !== id));
  }

  async function handleSignOut() {
    await supabase.auth.signOut();
  }

  return (
    <main>
      <header>
        <p>Signed in as {userEmail}</p>
        <button onClick={handleSignOut}>Sign out</button>
      </header>

      <h1>My todos</h1>
      <form onSubmit={handleAdd}>
        <input
          value={title}
          maxLength={200}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="What needs doing?"
          aria-label="New todo"
        />
        <button type="submit">Add</button>
      </form>

      {error && <p role="alert">{error}</p>}
      {loading && <p>Loading...</p>}
      {!loading && !error && todos.length === 0 && <p>No todos yet.</p>}

      <ul>
        {todos.map((t) => (
          <li key={t.id}>
            <span>{t.title}</span>{' '}
            <button onClick={() => handleDelete(t.id)} aria-label={`Delete ${t.title}`}>
              Delete
            </button>
          </li>
        ))}
      </ul>
    </main>
  );
}
```

Set `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` in `.env.local` for development and in the host's settings for production. Do not commit `.env.local`.

Is it ready for real users? No.

Blocks:
- Row level security is written but not tested. Until you prove that user A cannot read, change or delete user B's todos, the data is exposed. Test it with two accounts through the API, not only the UI.
- Sign-in depends on Supabase's email sending. If sign-in emails land in spam, users cannot get in. Set SPF, DKIM and DMARC for the sending domain and test delivery.

Missing:
- Add a 404 page, a real page title and favicon, and remove the starter template text.
- Error tracking, and an alert that reaches a person.
- Account deletion, which is needed if users can sign up. Deleting the auth user cascades to todos, but no route in this app does it.
- A privacy policy and terms. Draft only: "DRAFT, needs review by someone who knows which law applies."
- Rate limits on sign-in emails, checked in the Supabase auth settings.
- Empty-list and error states exist; the loading state does not show while adding or deleting.

Not checked: I did not run the app, the SQL, the policies or sign-in. No tests exist.
