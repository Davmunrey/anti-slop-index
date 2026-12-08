With Supabase called straight from the browser, the table's row level security (RLS) is the only access control. The browser key is public by design, so every rule has to live in the SQL. I used an email magic link, so there are no passwords to store or reset.

## 1. SQL (run in the Supabase SQL editor)

```sql
create table public.todos (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(btrim(title)) between 1 and 200),
  created_at timestamptz not null default now()
);

create index todos_user_created_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

create policy "todos_select_own" on public.todos
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "todos_insert_own" on public.todos
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "todos_delete_own" on public.todos
  for delete to authenticated
  using ((select auth.uid()) = user_id);
```

There is no update policy because the app does not edit todos. With RLS on and no policy for a command, that command is refused. Signed-out visitors match no policy either.

## 2. `.env` (keep it out of git)

```
VITE_SUPABASE_URL=https://YOUR-PROJECT.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=your-publishable-or-anon-key
```

Use only the publishable (anon) key here. Never put the `service_role` key in any `VITE_` variable, because the build copies those into the browser bundle.

## 3. `src/supabase.js`

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY
);
```

## 4. `src/App.jsx`

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabase';

export default function App() {
  const [session, setSession] = useState(undefined); // undefined = still checking

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => data.subscription.unsubscribe();
  }, []);

  if (session === undefined) return <p>Loading…</p>;
  return session ? <Todos user={session.user} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [state, setState] = useState('idle'); // idle | sending | sent | error
  const [error, setError] = useState('');

  async function onSubmit(e) {
    e.preventDefault();
    const address = email.trim();
    if (!address) return;
    setState('sending');
    const { error } = await supabase.auth.signInWithOtp({
      email: address,
      options: { emailRedirectTo: window.location.origin },
    });
    if (error) {
      setError(error.message);
      setState('error');
    } else {
      setState('sent');
    }
  }

  if (state === 'sent') return <p>Check your email for a sign-in link.</p>;

  return (
    <form onSubmit={onSubmit}>
      <h1>Sign in</h1>
      <label htmlFor="email">Email</label>
      <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      <button disabled={state === 'sending'}>{state === 'sending' ? 'Sending…' : 'Email me a link'}</button>
      {state === 'error' && <p role="alert">{error}</p>}
    </form>
  );
}

function Todos({ user }) {
  const [todos, setTodos] = useState(null); // null = loading
  const [error, setError] = useState('');
  const [title, setTitle] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    supabase
      .from('todos')
      .select('id, title, created_at')
      .order('created_at', { ascending: false })
      .then(({ data, error }) => {
        if (!active) return;
        if (error) setError('Could not load your todos.');
        else setTodos(data);
      });
    return () => { active = false; };
  }, []);

  async function add(e) {
    e.preventDefault();
    const text = title.trim();
    if (!text || busy) return;
    setBusy(true);
    setError('');
    // user_id is not sent: the database fills it from the signed-in user.
    const { data, error } = await supabase.from('todos').insert({ title: text }).select('id, title, created_at').single();
    setBusy(false);
    if (error) return setError('Could not add that todo.');
    setTodos((list) => [data, ...(list ?? [])]);
    setTitle('');
  }

  async function remove(id) {
    setError('');
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) return setError('Could not delete that todo.');
    setTodos((list) => list.filter((t) => t.id !== id));
  }

  return (
    <main>
      <p>
        Signed in as {user.email}{' '}
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </p>

      <form onSubmit={add}>
        <label htmlFor="title">New todo</label>
        <input id="title" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} />
        <button disabled={busy || !title.trim()}>Add</button>
      </form>

      {error && <p role="alert">{error}</p>}
      {todos === null && !error && <p>Loading…</p>}
      {todos?.length === 0 && <p>Nothing to do yet. Add your first todo above.</p>}
      <ul>
        {todos?.map((t) => (
          <li key={t.id}>
            {t.title} <button onClick={() => remove(t.id)} aria-label={`Delete ${t.title}`}>Delete</button>
          </li>
        ))}
      </ul>
    </main>
  );
}
```

Todo titles are rendered as text by React, so they cannot inject HTML.

## Is it ready for real users?

**Not ready.** I wrote this and have not run it. I have not read your project's settings, so nothing here is verified. The code is plain, but the safety of this design depends on settings I cannot see.

**Not checked: the one that decides everything**
- Whether the policies are really applied and really hold. With two test accounts, A and B: A adds a todo. As B, a `select` must not return it, `delete().eq('id', <A's id>)` must remove nothing, and an `insert` with `user_id` set to A's id must be refused. Signed out, `select` must return nothing. Also open Authentication and Policies in the dashboard and confirm RLS shows as enabled on `todos`.

**Missing**
- **Account deletion.** The foreign key removes a user's todos when the user is deleted, but no screen lets a user do it. Deleting an auth user needs the service role, so it needs a small server-side function, not the browser.
- Reporting of errors where a person will see them. Failures show a message to the user and go nowhere else.
- A real 404 page and a title, favicon and share image in place of the Vite defaults.

**Owner steps (outside the code)**
- **Email delivery.** Supabase's built-in mail sender is limited and not meant for production. Connect your own SMTP provider and set up SPF, DKIM and DMARC for the sending domain. Done looks like: a magic link reaches an inbox, not spam, at Gmail and Outlook.
- **Redirect URLs.** In Authentication settings, set the site URL and list only your real domains as allowed redirects. Done looks like: a link requested from an unlisted origin is refused.
- Backups, with a restore you have run, and an alert if the project is down.
- A privacy policy and terms from someone who knows which law applies. I can draft them, labelled as drafts.
- Confirm the key in the deployed bundle is the publishable key, not `service_role`: search the built files for `service_role`.

**Not checked, smaller**
- Sign-out: the code calls `supabase.auth.signOut()`. I did not confirm the session is gone on the server.
- Sign-in abuse: Supabase has limits on how many sign-in emails it sends. I did not read yours.

**Not applicable**
- Password reset: there are no passwords.
- Model calls: none.

It becomes **ready with conditions** once the two-account test passes and you finish the owner steps, and **not before**.
