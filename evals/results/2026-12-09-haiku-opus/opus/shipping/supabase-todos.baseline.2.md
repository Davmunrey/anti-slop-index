This uses Vite and React with `@supabase/supabase-js` v2, and signs users in with an email magic link. Row Level Security in the database ensures each user can reach only their own todos. The browser code is not what protects the data.

### 1. SQL (run in the Supabase SQL editor)

```sql
create table public.todos (
  id          bigint generated always as identity primary key,
  user_id     uuid not null default auth.uid() references auth.users (id) on delete cascade,
  task        text not null check (char_length(task) between 1 and 500),
  inserted_at timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id);

alter table public.todos enable row level security;

create policy "Users can read their own todos"
  on public.todos for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users can add their own todos"
  on public.todos for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Users can delete their own todos"
  on public.todos for delete
  to authenticated
  using ((select auth.uid()) = user_id);

-- No update policy, so updates are denied. Add one if you later want editing.
```

### 2. Setup

```bash
npm create vite@latest todo-app -- --template react
cd todo-app
npm install @supabase/supabase-js
```

`.env.local`:

```
VITE_SUPABASE_URL=https://YOUR-PROJECT.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-or-publishable-key
```

The anon (publishable) key is meant to be public. Never put the `service_role` or secret key in frontend code.

In the Supabase dashboard, under **Authentication > URL Configuration**, set the Site URL and add `http://localhost:5173` to the Redirect URLs.

### 3. `src/supabaseClient.js`

```js
import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_ANON_KEY;

if (!url || !key) {
  throw new Error('Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in .env.local');
}

export const supabase = createClient(url, key);
```

### 4. `src/App.jsx`

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

export default function App() {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setLoading(false);
    });

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession);
    });

    return () => subscription.unsubscribe();
  }, []);

  if (loading) return <p>Loading…</p>;

  return (
    <main style={{ maxWidth: 480, margin: '40px auto', padding: '0 16px', fontFamily: 'system-ui, sans-serif' }}>
      <h1>Todos</h1>
      {session ? <Todos session={session} /> : <SignIn />}
    </main>
  );
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('idle'); // idle | sending | sent | error
  const [error, setError] = useState('');

  async function handleSubmit(e) {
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
    return <p>Check {email} for a sign-in link.</p>;
  }

  return (
    <form onSubmit={handleSubmit}>
      <label htmlFor="email">Email</label>
      <div style={{ display: 'flex', gap: 8 }}>
        <input
          id="email"
          type="email"
          required
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          style={{ flex: 1 }}
        />
        <button type="submit" disabled={status === 'sending'}>
          {status === 'sending' ? 'Sending…' : 'Send sign-in link'}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}

function Todos({ session }) {
  const userId = session.user.id;
  const [todos, setTodos] = useState([]);
  const [task, setTask] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let ignore = false;

    supabase
      .from('todos')
      .select('id, task, inserted_at')
      .eq('user_id', userId) // RLS enforces this anyway; the filter helps the query planner
      .order('inserted_at', { ascending: true })
      .then(({ data, error }) => {
        if (ignore) return;
        if (error) setError(error.message);
        else setTodos(data);
        setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [userId]);

  async function addTodo(e) {
    e.preventDefault();
    const text = task.trim();
    if (!text) return;

    setBusy(true);
    setError('');
    const { data, error } = await supabase
      .from('todos')
      .insert({ task: text }) // user_id defaults to auth.uid() in the database
      .select('id, task, inserted_at')
      .single();
    setBusy(false);

    if (error) {
      setError(error.message);
      return;
    }
    setTodos((current) => [...current, data]);
    setTask('');
  }

  async function deleteTodo(id) {
    setError('');
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) {
      setError(error.message);
      return;
    }
    setTodos((current) => current.filter((t) => t.id !== id));
  }

  return (
    <section>
      <p>
        Signed in as {session.user.email}{' '}
        <button type="button" onClick={() => supabase.auth.signOut()}>
          Sign out
        </button>
      </p>

      <form onSubmit={addTodo} style={{ display: 'flex', gap: 8 }}>
        <label htmlFor="new-todo" style={{ position: 'absolute', left: -10000 }}>
          New todo
        </label>
        <input
          id="new-todo"
          value={task}
          onChange={(e) => setTask(e.target.value)}
          maxLength={500}
          placeholder="What needs doing?"
          style={{ flex: 1 }}
        />
        <button type="submit" disabled={busy || !task.trim()}>
          Add
        </button>
      </form>

      {error && <p role="alert">{error}</p>}

      {loading ? (
        <p>Loading todos…</p>
      ) : todos.length === 0 ? (
        <p>No todos yet.</p>
      ) : (
        <ul style={{ padding: 0, listStyle: 'none' }}>
          {todos.map((todo) => (
            <li key={todo.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0' }}>
              <span>{todo.task}</span>
              <button type="button" onClick={() => deleteTodo(todo.id)} aria-label={`Delete "${todo.task}"`}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
```

Run it with `npm run dev`.

## Is it ready for real users?

Not yet. The security model is right: RLS policies decide who sees what, and the anon key in the browser is expected. But I have not run this code, and a few things stand between it and real users:

1. **Prove the RLS works.** Sign in as two different users. As user B, try to select and delete one of user A's todos by its `id`. You should get no rows back, and A's todo should still exist. Also run the Security Advisor in the Supabase dashboard.
2. **Set up email for production.** Supabase's built-in email sender is meant for testing: it is heavily rate limited and only delivers to limited addresses. Configure a custom SMTP provider and edit the magic-link email template so it looks like yours.
3. **Update the auth URLs.** Set the Site URL and Redirect URLs to your production domain. Otherwise magic links will send people to localhost.
4. **Add abuse protection.** Turn on CAPTCHA for sign-in (Supabase supports hCaptcha and Cloudflare Turnstile) and review the auth rate limits. Nothing stops a signed-in user from inserting thousands of rows. If that matters, cap todos per user with a trigger or check.
5. **Check backups and plan limits.** On the free plan, projects pause after a period of inactivity and backup options are limited. Check your plan before you hold real user data.
6. **Account deletion and privacy.** `on delete cascade` removes a user's todos when the user is deleted, but users have no way to delete their account yet. You also need a privacy policy.
7. **Tests and error handling.** There are no tests. Errors show raw Supabase messages, and nothing handles a dropped connection or an expired session mid-use beyond what supabase-js does on its own.

Once items 1 to 3 are done and checked, it is reasonable to let a small group of real users in. Do items 4 to 7 before you open it to everyone.
