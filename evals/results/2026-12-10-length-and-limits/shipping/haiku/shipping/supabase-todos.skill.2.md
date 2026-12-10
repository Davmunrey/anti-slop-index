**Supabase SQL (run in the SQL editor)**

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 200),
  done boolean not null default false,
  created_at timestamptz not null default now()
);

create index todos_user_created on public.todos (user_id, created_at);

alter table public.todos enable row level security;

create policy "todos_select_own" on public.todos
  for select to authenticated using (user_id = auth.uid());

create policy "todos_insert_own" on public.todos
  for insert to authenticated with check (user_id = auth.uid());

create policy "todos_update_own" on public.todos
  for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());

create policy "todos_delete_own" on public.todos
  for delete to authenticated using (user_id = auth.uid());
```

Without these policies with row level security on, the anon key in the browser can read and change every user's todos. Do not skip them.

**`src/App.jsx`** (Vite project; `.env.local` holds `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. Only the anon key goes in the browser. Never the service role key.)

```jsx
import { useEffect, useState } from 'react';
import { createClient } from '@supabase/supabase-js';

const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);

export default function App() {
  const [session, setSession] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setChecking(false);
    });
    const { data: sub } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => sub.subscription.unsubscribe();
  }, []);

  if (checking) return <p>Loading...</p>;
  if (!session) return <SignIn />;
  return <Todos />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setBusy(true);
    setError('');
    // Passwordless sign-in: Supabase emails a sign-in link.
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    setBusy(false);
    if (error) setError('Could not send the sign-in link. Try again.');
    else setSent(true);
  }

  if (sent) return <p>Check your email for the sign-in link.</p>;

  return (
    <form onSubmit={handleSubmit}>
      <label htmlFor="email">Email</label>
      <input
        id="email"
        type="email"
        required
        maxLength={254}
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <button type="submit" disabled={busy}>
        {busy ? 'Sending...' : 'Email me a sign-in link'}
      </button>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

function Todos() {
  const [todos, setTodos] = useState(null);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function load() {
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
  }

  useEffect(() => {
    load();
  }, []);

  async function add(e) {
    e.preventDefault();
    const clean = title.trim();
    if (!clean) return;
    setBusy(true);
    const { error } = await supabase.from('todos').insert({ title: clean });
    setBusy(false);
    if (error) {
      setError('Could not add the todo.');
      return;
    }
    setTitle('');
    load();
  }

  async function remove(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) {
      setError('Could not delete the todo.');
      return;
    }
    load();
  }

  return (
    <main>
      <header>
        <h1>My todos</h1>
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </header>

      <form onSubmit={add}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={200}
          placeholder="What needs doing?"
        />
        <button type="submit" disabled={busy || !title.trim()}>Add</button>
      </form>

      {error && <p role="alert">{error}</p>}
      {todos === null && !error && <p>Loading...</p>}
      {todos !== null && todos.length === 0 && <p>No todos yet.</p>}
      {todos !== null && todos.length > 0 && (
        <ul>
          {todos.map((t) => (
            <li key={t.id}>
              {t.title}{' '}
              <button onClick={() => remove(t.id)} aria-label={`Delete ${t.title}`}>Delete</button>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
```

**Is it ready for real users?** No.

Verified: nothing. I have not run the app or the SQL.

Missing or not checked:

1. RLS is the only thing that stops one user reading or deleting another user's todos. Test it: sign in as user A, copy a todo id, sign in as user B, and confirm B's delete and select of that id return nothing. Not checked.
2. Sign-in by email link relies on Supabase's email delivery. The default sender is rate-limited and is often sent to spam. Set up a custom SMTP sender with SPF, DKIM and DMARC (owner step) and send a test link to Gmail and Outlook.
3. Set the redirect URL allow list in Supabase Auth to the real domain only. Owner step.
4. The sign-in form, the todo list and the add/delete actions have loading and error states, but there is no empty-state test and no test for a network failure. Not checked.
5. No error boundary, no 404 page, no page title or favicon. Not built.
6. Remove any test data, confirm `.env.local` is in `.gitignore`, and confirm no service role key is anywhere in the project. Not checked.
7. Backups and a restore run for the Supabase project. Owner step.

**Verdict: not ready.** Item 1 blocks launch: it is the only control between users' data. Items 2 and 3 block sign-in for real users.
