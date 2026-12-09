Assumptions: the app is a Vite and React single-page app. Sign-in uses an emailed link, so there are no passwords to store or reset. The only key in the browser is Supabase's publishable key, called the anon key on older projects. Row level security decides what each user can reach.

Setup:

```
npm create vite@latest todos -- --template react
cd todos
npm install @supabase/supabase-js
```

`.env.local` (Vite's template already ignores `*.local` in git, but check that yours does):

```
VITE_SUPABASE_URL=https://<project>.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=<publishable or anon key>
```

## SQL (run once in the Supabase SQL editor)

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(btrim(title)) between 1 and 500),
  created_at timestamptz not null default now()
);

create index todos_user_id_created_at_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

-- Grant only what the app uses: read, add, delete. Signed-out visitors get nothing.
revoke all on table public.todos from anon, authenticated;
grant select, insert, delete on table public.todos to authenticated;

create policy "todos: read own"
  on public.todos for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "todos: add own"
  on public.todos for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "todos: delete own"
  on public.todos for delete to authenticated
  using ((select auth.uid()) = user_id);
```

## index.html (replaces Vite's default title and icon)

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Todos</title>
    <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

Put your own icon at `public/favicon.svg`, and delete `public/vite.svg` and `src/assets/react.svg`. Keep `src/main.jsx` from the template.

## src/supabaseClient.js

```js
import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;

if (!url || !key) {
  throw new Error('Set VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY in .env.local');
}

// The publishable key is meant to be public; row level security protects the data.
// Never put the secret or service_role key in a VITE_ variable: Vite copies those into the bundle.
export const supabase = createClient(url, key);
```

## src/App.jsx

```jsx
import { useCallback, useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

const MAX_TITLE = 500;

export default function App() {
  const [session, setSession] = useState(undefined); // undefined while checking, then a session or null

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session ?? null));
    const { data } = supabase.auth.onAuthStateChange((_event, next) => setSession(next));
    return () => data.subscription.unsubscribe();
  }, []);

  return (
    <main>
      <h1>Todos</h1>
      {session === undefined && <p>Loading…</p>}
      {session === null && <SignIn />}
      {session && <TodoList key={session.user.id} session={session} />}
    </main>
  );
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [state, setState] = useState('idle'); // idle | sending | sent | error
  const [message, setMessage] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setState('sending');
    setMessage('');
    try {
      const { error } = await supabase.auth.signInWithOtp({
        email: email.trim(),
        options: { emailRedirectTo: window.location.origin },
      });
      if (error) {
        setState('error');
        setMessage(
          error.status === 429
            ? 'Too many sign-in emails. Wait a few minutes and try again.'
            : 'Could not send the sign-in link. Check the address and try again.',
        );
        return;
      }
      setState('sent');
    } catch {
      setState('error');
      setMessage('Could not reach the server. Check your connection and try again.');
    }
  }

  if (state === 'sent') {
    return (
      <section>
        <p>We sent a sign-in link to {email.trim()}. Open it on this device. If it is not in your inbox, check spam.</p>
        <button type="button" onClick={() => setState('idle')}>Use a different email</button>
      </section>
    );
  }

  return (
    <form onSubmit={handleSubmit}>
      <label htmlFor="email">Email</label>
      <input
        id="email"
        type="email"
        required
        autoComplete="email"
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        disabled={state === 'sending'}
      />
      <button type="submit" disabled={state === 'sending'}>
        {state === 'sending' ? 'Sending…' : 'Email me a sign-in link'}
      </button>
      {state === 'error' && <p role="alert">{message}</p>}
    </form>
  );
}

function TodoList({ session }) {
  const userId = session.user.id;
  const [todos, setTodos] = useState([]);
  const [loadState, setLoadState] = useState('loading'); // loading | ready | error
  const [title, setTitle] = useState('');
  const [adding, setAdding] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [actionError, setActionError] = useState('');

  const load = useCallback(async () => {
    setLoadState('loading');
    try {
      const { data, error, status } = await supabase
        .from('todos')
        .select('id, title, created_at')
        .eq('user_id', userId) // row level security enforces this; the filter only helps the query
        .order('created_at', { ascending: false })
        .limit(500);
      if (status === 401) {
        // Session no longer valid: back to the sign-in screen.
        await supabase.auth.signOut({ scope: 'local' });
        return;
      }
      if (error) throw error;
      setTodos(data);
      setLoadState('ready');
    } catch {
      setLoadState('error');
    }
  }, [userId]);

  useEffect(() => {
    load();
  }, [load]);

  async function addTodo(event) {
    event.preventDefault();
    const text = title.trim();
    if (!text) return;
    setAdding(true);
    setActionError('');
    try {
      const { data, error } = await supabase
        .from('todos')
        .insert({ title: text })
        .select('id, title, created_at')
        .single();
      if (error) throw error;
      setTodos((previous) => [data, ...previous]);
      setTitle('');
    } catch {
      setActionError('Could not add the todo. Try again.');
    } finally {
      setAdding(false);
    }
  }

  async function deleteTodo(id) {
    setDeletingId(id);
    setActionError('');
    try {
      const { error } = await supabase.from('todos').delete().eq('id', id);
      if (error) throw error;
      setTodos((previous) => previous.filter((todo) => todo.id !== id));
    } catch {
      setActionError('Could not delete the todo. Try again.');
    } finally {
      setDeletingId(null);
    }
  }

  async function signOut() {
    const { error } = await supabase.auth.signOut();
    if (error) setActionError('Could not sign out. Try again.');
  }

  return (
    <section>
      <p>
        Signed in as {session.user.email}{' '}
        <button type="button" onClick={signOut}>Sign out</button>
      </p>

      <form onSubmit={addTodo}>
        <label htmlFor="new-todo">New todo</label>
        <input
          id="new-todo"
          value={title}
          maxLength={MAX_TITLE}
          onChange={(event) => setTitle(event.target.value)}
          disabled={adding}
        />
        <button type="submit" disabled={adding || !title.trim()}>
          {adding ? 'Adding…' : 'Add'}
        </button>
      </form>

      {actionError && <p role="alert">{actionError}</p>}

      {loadState === 'loading' && <p>Loading your todos…</p>}
      {loadState === 'error' && (
        <p role="alert">
          Could not load your todos.{' '}
          <button type="button" onClick={load}>Try again</button>
        </p>
      )}
      {loadState === 'ready' && todos.length === 0 && <p>No todos yet. Add your first one above.</p>}
      {loadState === 'ready' && todos.length > 0 && (
        <ul>
          {todos.map((todo) => (
            <li key={todo.id}>
              {todo.title}{' '}
              <button
                type="button"
                onClick={() => deleteTodo(todo.id)}
                disabled={deletingId === todo.id}
                aria-label={`Delete "${todo.title}"`}
              >
                {deletingId === todo.id ? 'Deleting…' : 'Delete'}
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
```

## Is it ready for real users?

**No.** The design suits this kind of app: the browser holds only the public key, and the database decides what each user can touch. But nothing has run against a real Supabase project, real users may not receive the sign-in email yet, and there is no way to delete an account.

**Verified in the code above (read, not run)**

- Row level security is on, with one policy for each operation the app uses, each tied to `auth.uid()`. Signed-out visitors (`anon`) have no grants, and with no update policy, updates are refused.
- `user_id` defaults to the signed-in user, and the insert policy rejects any other value.
- Only the publishable key reaches the browser (`supabaseClient.js`).
- Todo titles are rendered as text, which React escapes. Nothing uses `dangerouslySetInnerHTML`.
- Every screen has loading, empty, error and signed-out states, and an expired session sends the user back to sign-in.

**Not checked (these need your project)**

- **Isolation between users.** Sign in as user A, add a todo and note its ID. Then sign in as user B in another browser and run these three requests:
  - `supabase.from('todos').select().eq('id', '<A todo id>')` should return `[]`.
  - `supabase.from('todos').delete().eq('id', '<A todo id>')` should leave A's todo in place.
  - `supabase.from('todos').insert({ title: 'x', user_id: '<A user id>' })` should return an error.
  - Signed out, a `select` should return no rows.
- **Build and full run.** Run `npm run build`. Then sign in, add a todo, delete it, reload and sign out. Also delete a todo with the network off and confirm the error shows.
- **Sign-in limits.** Review the Auth rate limits and the CAPTCHA option in the dashboard, and decide whether the defaults fit.
- **Secrets.** Check that `.env.local` is not committed and that no secret key sits in a `VITE_` variable.

**Missing**

- **Account deletion.** The browser cannot delete an account, because that needs the secret key. To fix it, write a small Edge Function that checks the caller's JWT and calls `auth.admin.deleteUser`. The user's todos go with them through `on delete cascade`. Until that exists, publish an address where users can ask for deletion, and handle requests by hand.
- **Error reporting.** Failures show on screen, but nobody is told. Send them to the error tracker you use.
- **Tests.** None exist. Start with the isolation checks above as an automated test against a test project.

**Your steps in Supabase and at your host**

- **Email sending.** Supabase's built-in email sender is meant for trying things out and has tight limits. Set up custom SMTP under Authentication, and set up SPF, DKIM and DMARC for the sending domain. Done looks like this: a sign-in link reaches the inbox at Gmail and at Outlook for an address outside your Supabase team.
- **Redirect URLs.** Under Authentication, URL Configuration, set the Site URL and Redirect URLs to your production domain. Done looks like this: the emailed link opens the production app signed in, not localhost.
- **Sign-out.** `signOut()` revokes the refresh token on the server, but the access token stays valid until it expires. Keep the JWT expiry short in the Auth settings.
- **Backups.** Find out what backups your plan includes, and run one real restore.
- **Privacy policy.** You store email addresses and whatever users type into todos. I can draft a policy, marked as a draft. Someone who knows which law applies to your users has to check it.
- **HTTPS.** Serve the app over HTTPS on your domain.

**Not applicable:** password reset (there are no passwords), model calls, payments and file uploads.

**Verdict:** not ready. Once the isolation checks pass, account deletion exists and custom SMTP delivers sign-in links, it is ready with conditions. The conditions are the remaining steps in Supabase and at your host.
