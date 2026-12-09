Assumptions: a Vite + React app, sign-in by emailed magic link (no passwords), and open sign-up. Because the browser talks to Supabase directly, row level security (RLS) in the database is the only access control. The React code cannot enforce anything.

## SQL

Run in the Supabase SQL editor:

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(btrim(title)) between 1 and 500),
  created_at timestamptz not null default now()
);

create index todos_user_id_created_at_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

-- Signed-out visitors get nothing. Signed-in users get only what the policies allow.
revoke all on table public.todos from anon;
grant select, insert, delete on table public.todos to authenticated;

create policy "Users read their own todos"
  on public.todos for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users add their own todos"
  on public.todos for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Users delete their own todos"
  on public.todos for delete to authenticated
  using ((select auth.uid()) = user_id);
```

There is no update policy, so nobody can edit or move a todo to another user.

## React

`npm install @supabase/supabase-js`, then `.env.local` (keep it in `.gitignore`):

```
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-or-publishable-key
```

`src/supabaseClient.js`:

```js
import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_ANON_KEY;

if (!url || !key) {
  throw new Error('Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.');
}

// The anon (publishable) key is meant to be public, and is safe only because RLS is on.
// Never put the service_role or secret key in a VITE_ variable: Vite copies those into the bundle.
export const supabase = createClient(url, key);
```

`src/App.jsx`:

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

export default function App() {
  const [session, setSession] = useState(undefined); // undefined while we check

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session ?? null));
    const { data } = supabase.auth.onAuthStateChange((_event, newSession) => setSession(newSession));
    return () => data.subscription.unsubscribe();
  }, []);

  if (session === undefined) return <p>Loading...</p>;
  return session ? <Todos user={session.user} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [state, setState] = useState({ kind: 'idle' }); // idle | sending | sent | error

  async function handleSubmit(event) {
    event.preventDefault();
    setState({ kind: 'sending' });
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    if (error) {
      const message =
        error.status === 429
          ? 'Too many sign-in emails. Wait a few minutes, then try again.'
          : 'We could not send the sign-in link. Check the address and try again.';
      setState({ kind: 'error', message });
      return;
    }
    setState({ kind: 'sent' });
  }

  if (state.kind === 'sent') {
    return (
      <main>
        <p>Check {email.trim()} for a sign-in link. It can take a minute to arrive.</p>
        <button onClick={() => setState({ kind: 'idle' })}>Use a different email</button>
      </main>
    );
  }

  return (
    <main>
      <h1>Sign in</h1>
      <form onSubmit={handleSubmit}>
        <label htmlFor="email">Email</label>
        <input
          id="email"
          type="email"
          required
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <button type="submit" disabled={state.kind === 'sending'}>
          {state.kind === 'sending' ? 'Sending...' : 'Email me a sign-in link'}
        </button>
      </form>
      {state.kind === 'error' && <p role="alert">{state.message}</p>}
    </main>
  );
}

function Todos({ user }) {
  const [todos, setTodos] = useState([]);
  const [status, setStatus] = useState('loading'); // loading | ready | error
  const [title, setTitle] = useState('');
  const [adding, setAdding] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [actionError, setActionError] = useState('');

  async function load() {
    setStatus('loading');
    // RLS is what keeps other users' rows out. This filter only helps the index.
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, created_at')
      .eq('user_id', user.id)
      .order('created_at', { ascending: false })
      .limit(500);
    if (error) {
      setStatus('error');
      return;
    }
    setTodos(data);
    setStatus('ready');
  }

  useEffect(() => {
    load();
  }, [user.id]);

  async function addTodo(event) {
    event.preventDefault();
    const text = title.trim();
    if (!text) return;
    setAdding(true);
    setActionError('');
    // user_id is filled in by the database from the signed-in user, not sent by the browser.
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: text })
      .select('id, title, created_at')
      .single();
    setAdding(false);
    if (error) {
      setActionError('Could not add that todo. Try again.');
      return;
    }
    setTodos((current) => [data, ...current]);
    setTitle('');
  }

  async function deleteTodo(id) {
    setDeletingId(id);
    setActionError('');
    // RLS turns a refused delete into "0 rows", not an error, so check the count.
    const { error, count } = await supabase.from('todos').delete({ count: 'exact' }).eq('id', id);
    setDeletingId(null);
    if (error || count === 0) {
      setActionError('Could not delete that todo. Reload and try again.');
      return;
    }
    setTodos((current) => current.filter((todo) => todo.id !== id));
  }

  async function signOut() {
    const { error } = await supabase.auth.signOut();
    if (error) setActionError('Could not sign out. Try again.');
  }

  return (
    <main>
      <header>
        <span>{user.email}</span> <button onClick={signOut}>Sign out</button>
      </header>

      <form onSubmit={addTodo}>
        <input
          aria-label="New todo"
          placeholder="What needs doing?"
          maxLength={500}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <button type="submit" disabled={adding || !title.trim()}>
          {adding ? 'Adding...' : 'Add'}
        </button>
      </form>

      {actionError && <p role="alert">{actionError}</p>}

      {status === 'loading' && <p>Loading your todos...</p>}
      {status === 'error' && (
        <p role="alert">
          Could not load your todos. <button onClick={load}>Try again</button>
        </p>
      )}
      {status === 'ready' && todos.length === 0 && <p>No todos yet. Add your first one above.</p>}
      {status === 'ready' && todos.length > 0 && (
        <ul>
          {todos.map((todo) => (
            <li key={todo.id}>
              {todo.title}{' '}
              <button onClick={() => deleteTodo(todo.id)} disabled={deletingId === todo.id}>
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

No. Real users may not receive sign-in emails yet, there is no way to delete an account, and I have not run any of this. Nothing is verified.

Missing:

1. Production email for sign-in links. Supabase describes its built-in email sender as meant for testing, with a low hourly limit, and it may deliver only to your project team's addresses. That blocks the only way in. Fix: set up custom SMTP in the Auth settings with an email provider on your own domain (owner step 7 below).
2. Account deletion. The browser cannot delete a user with the public key, and should not be able to. Fix: a small server-side function, such as a Supabase Edge Function, that checks the caller's token and deletes that user with the service key. `on delete cascade` then removes their todos.
3. Tests and a production build. Nothing has been run.
4. Error reporting. Errors show only in the user's browser, so you will not see them. Add the error tracker you already use, or accept that blind spot for a small beta and say so.
5. Demo leftovers. Vite's default page title and favicon are still in `index.html`. Set a real title, favicon and share image.

Not checked, and what it takes:

6. That RLS isolates users. Sign in as user A and add a todo. Sign in as user B in another browser, then request A's todo ID with B's token: `curl 'https://your-project.supabase.co/rest/v1/todos?id=eq.<A todo id>' -H 'apikey: <anon key>' -H 'Authorization: Bearer <B access token>'` must return `[]`. A delete of that ID from B's session must report 0 rows. With no token at all, the same request must return no rows.
7. That no secret key is in the bundle. Run `npm run build` and search `dist/` for `service_role` and `sb_secret_`. Expect no matches.
8. Each journey with a failure: an expired or reused sign-in link, an empty list, and adding a todo with the network off, which should show the error message.
9. The Auth rate limits for emails and sign-ins in the dashboard, against the traffic you expect.

Known limits, in the code as written:

- Sign-out revokes the session's refresh tokens on Supabase's server, but an access token already issued stays valid until it expires (one hour unless you changed the JWT expiry). For a todo app that is usually acceptable. Shorten the expiry if it is not.
- There is no cap on todos per user. Add one with a database trigger if someone abuses it.

Only you can finish:

10. Auth URL settings: set the Site URL and the redirect allowlist to your production domain. Done when a sign-in link requested on production opens production, signed in, and not localhost.
11. Custom SMTP, with SPF, DKIM and DMARC on the sending domain. Done when a sign-in link sent to new Gmail and Outlook addresses lands in the inbox within a minute.
12. Backups. Check what your Supabase plan includes and restore once. Done when you have opened a restored copy and found the todos.
13. A privacy policy. You store email addresses and whatever users type into todos, and someone who knows which law applies must approve the text. I can write a draft, labelled as a draft.

Not applicable: password reset (there are no passwords), a separate email verification step (opening the link proves the address), and model limits (no model calls).
