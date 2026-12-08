Assumptions: Vite with React and JavaScript. Sign-in is by email link (no password). Because the browser talks to Supabase directly, row level security is the only access control, so the SQL matters more than the React code.

Install: `npm i @supabase/supabase-js`

## 1. SQL: run in the Supabase SQL editor

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 200),
  created_at timestamptz not null default now()
);

create index todos_user_created_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

grant select, insert, delete on public.todos to authenticated;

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

There is no update policy because the app does not update todos.

## 2. `.env.example`

```
# Anything starting with VITE_ is copied into the browser bundle.
# Use the publishable (anon) key only. Never put the service_role key here.
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=your-publishable-key
```

Copy it to `.env.local`, fill it in, and keep `.env.local` out of version control.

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
  const [session, setSession] = useState(undefined); // undefined while checking

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => data.subscription.unsubscribe();
  }, []);

  if (session === undefined) return <p>Loading...</p>;
  return session ? <Todos user={session.user} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [state, setState] = useState({ status: 'idle' });

  async function submit(e) {
    e.preventDefault();
    setState({ status: 'sending' });
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    setState(
      error
        ? { status: 'error', message: 'Could not send the link. Wait a minute and try again.' }
        : { status: 'sent' }
    );
  }

  if (state.status === 'sent') {
    return <p>Check your email for a sign-in link. You can close this tab.</p>;
  }

  return (
    <form onSubmit={submit}>
      <h1>Sign in</h1>
      <label htmlFor="email">Email address</label>
      <input
        id="email"
        type="email"
        required
        autoComplete="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <button type="submit" disabled={state.status === 'sending'}>
        {state.status === 'sending' ? 'Sending...' : 'Email me a link'}
      </button>
      {state.status === 'error' && <p role="alert">{state.message}</p>}
    </form>
  );
}

function Todos({ user }) {
  const [list, setList] = useState({ status: 'loading', items: [] });
  const [title, setTitle] = useState('');
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState('');

  async function load() {
    setList({ status: 'loading', items: [] });
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, created_at')
      .order('created_at', { ascending: false });
    setList(error ? { status: 'error', items: [] } : { status: 'ready', items: data });
  }

  useEffect(() => {
    load();
  }, []);

  async function add(e) {
    e.preventDefault();
    const text = title.trim();
    if (!text) return;
    setBusy(true);
    setActionError('');
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: text }) // user_id is filled in by the database
      .select('id, title, created_at')
      .single();
    setBusy(false);
    if (error) {
      setActionError('Could not add that todo. Try again.');
      return;
    }
    setTitle('');
    setList((l) => ({ ...l, items: [data, ...l.items] }));
  }

  async function remove(id) {
    setActionError('');
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) {
      setActionError('Could not delete that todo. Try again.');
      return;
    }
    setList((l) => ({ ...l, items: l.items.filter((t) => t.id !== id) }));
  }

  return (
    <main>
      <header>
        <span>{user.email}</span>
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </header>

      <form onSubmit={add}>
        <label htmlFor="title">New todo</label>
        <input id="title" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} />
        <button type="submit" disabled={busy || !title.trim()}>Add</button>
      </form>

      {actionError && <p role="alert">{actionError}</p>}

      {list.status === 'loading' && <p>Loading your todos...</p>}
      {list.status === 'error' && (
        <p role="alert">
          Could not load your todos. <button onClick={load}>Try again</button>
        </p>
      )}
      {list.status === 'ready' && list.items.length === 0 && <p>No todos yet. Add your first one above.</p>}
      {list.status === 'ready' && list.items.length > 0 && (
        <ul>
          {list.items.map((t) => (
            <li key={t.id}>
              {t.title} <button onClick={() => remove(t.id)}>Delete</button>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
```

Todo titles are rendered as text, never as HTML.

## Is it ready for real users?

No. Not ready. I have not run any of it.

**Verified by reading the code above**
- The browser holds only the publishable key. No service key appears in the client code.
- RLS is switched on for `todos`, and select, insert and delete are each limited to rows where `user_id` is the caller. `user_id` defaults to the caller, and the insert check refuses a row for anyone else.
- Titles are limited to 200 characters in the table and in the input.
- The screen has loading, empty, error and signed-out states, and sign-out is wired to Supabase.

**Not checked, and what it takes**
- That the SQL ran and RLS is really on. Run `select relrowsecurity from pg_class where oid = 'public.todos'::regclass;` and expect `true`.
- The two-user test, which is the one that matters. Sign in as A and add a todo. Sign in as B in another browser profile. B must see an empty list. From B's console, `supabase.from('todos').delete().eq('id', <A's todo id>)` must delete nothing, and an insert with A's `user_id` must be refused.
- That the build holds no service key: `grep -r service_role dist` should print nothing.
- That the sign-in link works end to end, and that sign-out then blocks access.

**Missing**
- Page title, favicon and share image. Vite's defaults are still there.
- A 404 and an error fallback for your host. Single-page apps need a rewrite to `index.html`.
- Error reporting that reaches a person. Failures happen in the browser and nobody will see them.
- Account deletion. Deleting a Supabase user needs the admin key, so it needs a small server-side function, not browser code. When a user is deleted, `on delete cascade` removes their todos.

**Steps for you as owner**
- Custom SMTP. Supabase's built-in email sender is meant for testing and is limited to a handful of emails; check the current limit in your dashboard. On launch day, sign-in links will fail for new users. Done looks like links arriving in the inbox from your own domain.
- SPF, DKIM and DMARC on that sending domain. Done looks like all three showing as pass in a received message's headers.
- In the Supabase auth settings, set the Site URL and the allowed redirect URLs to your real domain. Done looks like a sign-in link from production landing on production, not on localhost.
- Check which backups your Supabase plan includes, and run a restore once.
- An uptime alert on the app URL.
- A privacy policy and terms. You store email addresses, and which law applies depends on where you and your users are. I can draft them, labelled as drafts, for someone who knows the rules to review.

**Not applicable:** password reset (there are no passwords), model calls and spending caps.

## Verdict

Not ready. The email sender will block sign-in for real users, and the isolation between users has not been tested. When the two-user test passes and SMTP is set up, the verdict becomes ready with conditions, and the conditions are the owner steps above.
