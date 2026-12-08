I assumed Vite with React, `@supabase/supabase-js` v2, and sign-in by emailed magic link. Install: `npm i @supabase/supabase-js`. In Vite, only variables starting with `VITE_` reach the browser, so use the project URL and the anon (publishable) key there. Never put the service role key in this app.

## 1. SQL (Supabase SQL editor)

```sql
create table public.todos (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 500),
  done boolean not null default false,
  created_at timestamptz not null default now()
);
create index todos_user_id_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

create policy "read own todos" on public.todos
  for select to authenticated using ((select auth.uid()) = user_id);

create policy "add own todos" on public.todos
  for insert to authenticated with check ((select auth.uid()) = user_id);

create policy "delete own todos" on public.todos
  for delete to authenticated using ((select auth.uid()) = user_id);
```

The browser holds the anon key, so row level security is the only thing between one user and another's data. `user_id` is filled by the database from the session, so the client never sends it and cannot forge it. There is no update policy, so nothing can be changed in place; add one with the same `using` and `with check` if you add editing.

## 2. `src/supabase.js`

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

`.env.local` (keep it out of git):

```
VITE_SUPABASE_URL=your project url
VITE_SUPABASE_ANON_KEY=your anon key
```

## 3. `src/App.jsx`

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
  const [status, setStatus] = useState({ kind: 'idle' });

  async function submit(e) {
    e.preventDefault();
    setStatus({ kind: 'loading' });
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    setStatus(error ? { kind: 'error', message: error.message } : { kind: 'sent' });
  }

  if (status.kind === 'sent') return <p>Check your email for the sign-in link.</p>;
  return (
    <form onSubmit={submit}>
      <h1>Sign in</h1>
      <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
        placeholder="you@example.com" aria-label="Email address" />
      <button disabled={status.kind === 'loading'}>
        {status.kind === 'loading' ? 'Sending…' : 'Email me a link'}
      </button>
      {status.kind === 'error' && <p role="alert">{status.message}</p>}
    </form>
  );
}

function Todos({ user }) {
  const [todos, setTodos] = useState(null); // null = loading
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');

  async function load() {
    const { data, error } = await supabase
      .from('todos').select('id, title').order('created_at', { ascending: false });
    if (error) { setError('Could not load your todos. Please try again.'); setTodos([]); return; }
    setError('');
    setTodos(data);
  }
  useEffect(() => { load(); }, []);

  async function add(e) {
    e.preventDefault();
    const t = title.trim();
    if (!t) return;
    const { error } = await supabase.from('todos').insert({ title: t }); // user_id comes from the database
    if (error) return setError('Could not add that todo.');
    setTitle('');
    load();
  }

  async function remove(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) return setError('Could not delete that todo.');
    setTodos((list) => list.filter((x) => x.id !== id));
  }

  return (
    <main>
      <p>Signed in as {user.email} <button onClick={() => supabase.auth.signOut()}>Sign out</button></p>
      <form onSubmit={add}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={500}
          placeholder="What needs doing?" aria-label="New todo" />
        <button>Add</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {todos === null && <p>Loading…</p>}
      {todos?.length === 0 && !error && <p>Nothing to do yet. Add your first todo.</p>}
      <ul>
        {todos?.map((t) => (
          <li key={t.id}>{t.title} <button onClick={() => remove(t.id)}>Delete</button></li>
        ))}
      </ul>
    </main>
  );
}
```

React escapes the todo text, so a title containing HTML shows as text.

## Is it ready for real users? No.

I have not run any of this, so nothing is verified yet: not the SQL, not the sign-in, not the policies.

**Do first (not checked, takes minutes)**
- Create two users. As user B, request a todo that belongs to user A, by its ID, through the Supabase client. Done looks like: an empty result, and a delete of A's row removes nothing. Also try with no session: you should get nothing.
- Check in the dashboard that `todos` shows RLS enabled with three policies, and run the Security Advisor to see no table without RLS.
- The failure paths: wrong email format, offline, a todo of 501 characters, an expired sign-in link.

**Missing in the code**
- **Account deletion.** The browser cannot delete an auth user safely. It needs a small server function that uses the service role key, or a way for you to do it on request. The `on delete cascade` above will remove their todos when the user goes.
- Real 404 and 500 pages, error reporting somewhere a person will see it, and a favicon and page title in `index.html` that are not the Vite defaults.
- Tests. None exist.

**For you to finish**
- **Email sending.** Supabase's built-in email service is meant for trying things out and allows only a few messages per hour. For real users, set up your own SMTP provider, with SPF, DKIM and DMARC on your sending domain. Done looks like: a sign-in link from your domain lands in the inbox of Gmail and Outlook, not in spam.
- In Auth settings, set the Site URL and the allowed redirect URLs to your real domain only, and check the email rate limits fit your launch.
- Check which backups your Supabase plan includes, and run one restore.
- Confirm the service role key is nowhere in this repository or in the deployed bundle.
- A privacy policy and terms. Emails and todos are personal data, so someone who knows which law applies should write or review them. I can draft them, labelled as drafts.
