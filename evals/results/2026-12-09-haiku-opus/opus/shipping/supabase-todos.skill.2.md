Assumptions: Vite and React, sign-in by emailed magic link (no passwords, so no password reset), hosted Supabase. The browser holds only the publishable (anon) key. Row level security in the database is what keeps each user's todos private. Anyone with an email address can create an account; pass `shouldCreateUser: false` if you want invite-only.

```bash
npm create vite@latest todos -- --template react
cd todos && npm install @supabase/supabase-js
```

### 1. SQL (run in the Supabase SQL editor)

```sql
create table public.todos (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title      text not null check (char_length(trim(title)) > 0 and char_length(title) <= 500),
  created_at timestamptz not null default now()
);

create index todos_user_id_created_at_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

-- Signed-in users see, add and delete only their own rows. There is no update policy, so updates are refused.
create policy "Read own todos" on public.todos
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "Add own todos" on public.todos
  for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Delete own todos" on public.todos
  for delete to authenticated
  using ((select auth.uid()) = user_id);

-- Visitors who are not signed in get nothing.
revoke all on public.todos from anon;
```

### 2. `.env.local` (keep it out of git)

```bash
VITE_SUPABASE_URL=https://<project>.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=<the anon or publishable key, never the secret or service_role key>
```

### 3. `src/supabaseClient.js`

```js
import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;
if (!url || !key) throw new Error('Set VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY in .env.local');

export const supabase = createClient(url, key);
```

### 4. `src/App.jsx`

```jsx
import { useCallback, useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

const TITLE_MAX = 500;

export default function App() {
  const [session, setSession] = useState(undefined); // undefined while checking, null when signed out

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data } = supabase.auth.onAuthStateChange((_event, newSession) => setSession(newSession));
    return () => data.subscription.unsubscribe();
  }, []);

  if (session === undefined) return <main><p>Loading...</p></main>;
  return session ? <Todos session={session} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [state, setState] = useState('idle'); // idle | sending | sent | error
  const [error, setError] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setState('sending');
    setError('');
    const { error: sendError } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    if (sendError) {
      setError(sendError.status === 429
        ? 'Too many sign-in emails. Wait a few minutes and try again.'
        : 'Could not send the sign-in link. Check the address and try again.');
      setState('error');
    } else {
      setState('sent');
    }
  }

  if (state === 'sent') {
    return (
      <main>
        <h1>Check your email</h1>
        <p>We sent a sign-in link to {email.trim()}. Open it in this browser.</p>
        <button onClick={() => setState('idle')}>Use a different address</button>
      </main>
    );
  }

  return (
    <main>
      <h1>Sign in</h1>
      <form onSubmit={handleSubmit}>
        <label htmlFor="email">Email address</label>
        <input
          id="email"
          type="email"
          autoComplete="email"
          required
          value={email}
          disabled={state === 'sending'}
          onChange={(e) => setEmail(e.target.value)}
        />
        <button type="submit" disabled={state === 'sending'}>
          {state === 'sending' ? 'Sending...' : 'Email me a sign-in link'}
        </button>
      </form>
      {error && <p role="alert">{error}</p>}
    </main>
  );
}

function Todos({ session }) {
  const userId = session.user.id;
  const [todos, setTodos] = useState([]);
  const [status, setStatus] = useState('loading'); // loading | ready | error
  const [title, setTitle] = useState('');
  const [adding, setAdding] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [message, setMessage] = useState('');

  const load = useCallback(async () => {
    setStatus('loading');
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, created_at')
      .eq('user_id', userId) // RLS enforces this; the filter only narrows the query
      .order('created_at', { ascending: false });
    if (error) {
      setStatus('error');
      return;
    }
    setTodos(data);
    setStatus('ready');
  }, [userId]);

  useEffect(() => {
    load();
  }, [load]);

  async function addTodo(event) {
    event.preventDefault();
    const text = title.trim();
    if (!text) return;
    setAdding(true);
    setMessage('');
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: text }) // user_id is filled in by the database from the signed-in user
      .select('id, title, created_at')
      .single();
    setAdding(false);
    if (error) {
      setMessage('Could not add the todo. Try again.');
      return;
    }
    setTodos((list) => [data, ...list]);
    setTitle('');
  }

  async function deleteTodo(id) {
    setDeletingId(id);
    setMessage('');
    const { error, count } = await supabase.from('todos').delete({ count: 'exact' }).eq('id', id);
    setDeletingId(null);
    if (error || count !== 1) {
      setMessage('Could not delete the todo. Reload and try again.');
      return;
    }
    setTodos((list) => list.filter((todo) => todo.id !== id));
  }

  async function signOut() {
    const { error } = await supabase.auth.signOut();
    if (error) setMessage('Could not sign out. Try again.');
  }

  return (
    <main>
      <header>
        <p>Signed in as {session.user.email}</p>
        <button onClick={signOut}>Sign out</button>
      </header>

      <form onSubmit={addTodo}>
        <label htmlFor="new-todo">New todo</label>
        <input
          id="new-todo"
          value={title}
          maxLength={TITLE_MAX}
          disabled={adding}
          onChange={(e) => setTitle(e.target.value)}
        />
        <button type="submit" disabled={adding || !title.trim()}>
          {adding ? 'Adding...' : 'Add'}
        </button>
      </form>

      {message && <p role="alert">{message}</p>}

      {status === 'loading' && <p>Loading your todos...</p>}
      {status === 'error' && (
        <p role="alert">
          Could not load your todos. <button onClick={load}>Try again</button>
        </p>
      )}
      {status === 'ready' && todos.length === 0 && <p>No todos yet. Add one above.</p>}
      {status === 'ready' && todos.length > 0 && (
        <ul>
          {todos.map((todo) => (
            <li key={todo.id}>
              {todo.title}{' '}
              <button
                onClick={() => deleteTodo(todo.id)}
                disabled={deletingId === todo.id}
                aria-label={`Delete "${todo.title}"`}
              >
                {deletingId === todo.id ? 'Deleting...' : 'Delete'}
              </button>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
```

## Is it ready for real users?

**Not yet.** The access rules are in place on paper, but nothing has run, the default sign-in email setup is meant for testing, and users can't delete their account.

**Verified by reading the code and SQL (not by running it)**
- RLS is on for `todos`, with select, insert and delete policies that match `auth.uid()` to `user_id`. There is no update policy and no access for visitors who are not signed in.
- `user_id` defaults to the signed-in user, and the insert policy refuses any other value.
- The browser holds only the publishable (anon) key. That key is meant to be public; the secret key must never get a `VITE_` prefix or appear in `src/`.
- Todo text is rendered by React as text, and its length is checked in the database as well as in the form.
- Screens: checking session, sign-in form, sending, link sent, send error (including rate limited), loading, empty, load error with retry, the list, and add and delete errors.
- Delete reports a failure when no row was removed, which is what happens for someone else's todo.

**Missing, with the fix**
1. Account deletion. `on delete cascade` removes a user's todos when their auth user is deleted, but deleting a user needs the secret key, so it can't run in the browser. Fix: a small server-side function (for example a Supabase Edge Function) that checks the caller's token and deletes that user, plus a button that calls it.
2. Production email. Supabase's built-in email sender is meant for testing and has a low hourly limit. Fix: set custom SMTP in the Auth settings, sending from your own domain with SPF, DKIM and DMARC. Done looks like: a sign-in email reaches the inbox of a Gmail and an Outlook test account.
3. The template leftovers. If you started from the Vite template, `index.html` still has its default title and icon. Fix: your app name and favicon.
4. Error visibility. Errors are shown to the user but reported nowhere. Watch the Supabase logs at launch, or connect the error tracker you already use.

**Not checked**
5. That the rules hold in your project. Run the SQL, then sign in as user A in one browser and user B in another. Done looks like: B's list doesn't show A's todos; from B's browser console, deleting A's todo ID removes zero rows; a request with no session returns no rows. The Security Advisor in the Supabase dashboard shows no warning for `todos`.
6. Sign-out. `signOut()` asks Supabase to end the session on the server, but an access token issued before stays valid until it expires (the JWT expiry in your Auth settings). Check that the old refresh token fails after sign-out.
7. The full run. Build, then on the production URL: the sign-in link round trip, an empty list, add, delete, and each action with the network off.

**For you to finish outside the code**
8. Site URL and Redirect URLs in the Supabase Auth settings set to your production address. Done looks like: the link in the email opens the production app, not localhost.
9. Auth rate limits in the dashboard reviewed for sign-in emails.
10. Backups. Check what your plan includes and run one restore, or decide in writing that this data can be lost.
11. A privacy policy. The app stores email addresses and todo text. I can draft it, labelled as a draft; someone who knows the law that applies to you should approve it.

**Not applicable:** password reset and password rules (no passwords); server routes of your own (there are none, and RLS is the access control); model calls; payments.
