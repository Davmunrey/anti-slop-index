Assumptions: Vite and React, `@supabase/supabase-js` v2, sign-in by email link (no password, so no password reset), and the project already exists. Only the public anon key goes in the browser. Row Level Security is what keeps users apart, so the SQL below matters more than the React.

SQL (run in the Supabase SQL editor):

```sql
create table public.todos (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title      text not null check (char_length(title) between 1 and 200),
  created_at timestamptz not null default now()
);

create index todos_user_created on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

create policy "read own todos" on public.todos
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "add own todos" on public.todos
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "delete own todos" on public.todos
  for delete to authenticated
  using ((select auth.uid()) = user_id);
```

There is no update policy because the app never edits a todo. `user_id` is filled by the database from the signed-in user, so the browser never sends it.

`.env` (keep it out of git; add it to `.gitignore`):

```
VITE_SUPABASE_URL=https://YOUR-PROJECT.supabase.co
VITE_SUPABASE_ANON_KEY=YOUR-ANON-KEY
```

Never put the `service_role` key in any variable that starts with `VITE_`. It bypasses RLS and would be public.

`src/supabaseClient.js`:

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

`src/App.jsx`:

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

export default function App() {
  const [session, setSession] = useState(undefined); // undefined = still checking

  useEffect(() => {
    supabase.auth
      .getSession()
      .then(({ data }) => setSession(data.session))
      .catch(() => setSession(null));
    const { data } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => data.subscription.unsubscribe();
  }, []);

  if (session === undefined) return <p>Loading…</p>;
  return session ? <Todos /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('idle'); // idle | sending | sent | error
  const [error, setError] = useState('');

  async function onSubmit(e) {
    e.preventDefault();
    setStatus('sending');
    setError('');
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    if (error) {
      setError(error.message);
      setStatus('error');
    } else {
      setStatus('sent');
    }
  }

  if (status === 'sent') {
    return <p>Check your email for a sign-in link. You can close this tab.</p>;
  }

  return (
    <form onSubmit={onSubmit}>
      <h1>Sign in</h1>
      <label htmlFor="email">Email</label>
      <input
        id="email"
        type="email"
        required
        autoComplete="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <button type="submit" disabled={status === 'sending'}>
        {status === 'sending' ? 'Sending…' : 'Email me a link'}
      </button>
      {status === 'error' && <p role="alert">{error}</p>}
    </form>
  );
}

function Todos() {
  const [todos, setTodos] = useState([]);
  const [status, setStatus] = useState('loading'); // loading | ready | error
  const [loadError, setLoadError] = useState('');
  const [actionError, setActionError] = useState('');
  const [title, setTitle] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    supabase
      .from('todos')
      .select('id, title')
      .order('created_at', { ascending: false })
      .then(({ data, error }) => {
        if (cancelled) return;
        if (error) {
          setLoadError(error.message);
          setStatus('error');
        } else {
          setTodos(data);
          setStatus('ready');
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function addTodo(e) {
    e.preventDefault();
    const clean = title.trim();
    if (!clean) return;
    setBusy(true);
    setActionError('');
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: clean })
      .select('id, title')
      .single();
    setBusy(false);
    if (error) return setActionError(error.message);
    setTodos((list) => [data, ...list]);
    setTitle('');
  }

  async function removeTodo(id) {
    setActionError('');
    // .select() returns the deleted rows, so zero rows means nothing was deleted.
    const { data, error } = await supabase.from('todos').delete().eq('id', id).select('id');
    if (error || !data || data.length === 0) {
      return setActionError(error ? error.message : 'Could not delete that todo.');
    }
    setTodos((list) => list.filter((t) => t.id !== id));
  }

  return (
    <main>
      <header>
        <h1>My todos</h1>
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </header>

      <form onSubmit={addTodo}>
        <label htmlFor="title">New todo</label>
        <input
          id="title"
          value={title}
          maxLength={200}
          onChange={(e) => setTitle(e.target.value)}
        />
        <button type="submit" disabled={busy || !title.trim()}>
          {busy ? 'Adding…' : 'Add'}
        </button>
      </form>

      {actionError && <p role="alert">{actionError}</p>}
      {status === 'loading' && <p>Loading your todos…</p>}
      {status === 'error' && <p role="alert">Could not load your todos: {loadError}</p>}
      {status === 'ready' && todos.length === 0 && <p>Nothing to do yet. Add your first todo above.</p>}
      {status === 'ready' && todos.length > 0 && (
        <ul>
          {todos.map((t) => (
            <li key={t.id}>
              {t.title} <button onClick={() => removeTodo(t.id)}>Delete</button>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
```

Todo titles render as text, so React escapes them. The queries go through the Supabase client, which sends parameters, not pasted SQL.

Is it ready for real users? No. I have not run any of it, so nothing is verified yet.

Missing (fix in code):
- Account deletion. A user cannot delete their own account from the browser, because that needs the service key, which must stay on a server. Add a small server function (an Edge Function, for example) that checks who is asking and then deletes that user. `on delete cascade` will remove their todos.
- Page title, favicon and share image in `index.html` are still the Vite defaults until you change them.
- Real 404 and 500 pages for your host, and error reporting somewhere you will see it.

Not checked (needs you to run it):
- Two-user test: sign in as user A, add a todo, note its `id`. Sign in as user B and try to delete that `id` and to list it. Done looks like: B sees an empty list and the delete returns zero rows (the app shows "Could not delete that todo"). This proves the policies work. A table with RLS off would fail this test, and it would be wide open to anyone with your anon key.
- That RLS shows as enabled for `todos` in the Supabase dashboard, and that the security advisor shows no warnings for this table.
- Failure states: turn off your network and confirm the load error appears, and submit an empty todo and an invalid email.
- The build: run it and search the output for `service_role`. It must not appear.

Owner steps:
- In Supabase Auth settings, set the Site URL and the allowed redirect URLs to your real domain, or the sign-in links will point at the wrong place.
- Supabase's built-in email sender is for testing and is heavily limited. Set up your own email provider before real users arrive, with SPF, DKIM and DMARC on the sending domain. Done looks like: a sign-in email reaches the inbox, not spam.
- Check the auth rate limits in your project and set them to what you want. I have not seen your settings.
- Backups: confirm what your Supabase plan includes and run one restore into a separate project.
- An uptime alert on the site, and a privacy policy and terms. I can draft those, labelled as drafts, but someone who knows your law must approve them.

Not applicable: password reset and password rules, because there are no passwords; email verification is covered by the email link itself.

Verdict: not ready. It becomes ready with conditions once the two-user test passes, account deletion exists and the defaults are replaced, and only the owner steps remain.
