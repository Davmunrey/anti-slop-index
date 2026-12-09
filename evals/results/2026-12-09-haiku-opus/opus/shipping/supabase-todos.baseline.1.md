Because the browser talks to Supabase directly, **the SQL is the security layer**: Row Level Security is what stops one user from reading or deleting another user's todos. The React code alone can't enforce that.

## 1. SQL (Supabase SQL editor)

```sql
create table public.todos (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title      text not null check (char_length(title) between 1 and 500),
  created_at timestamptz not null default now()
);

create index todos_user_id_created_at_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

-- Only signed-in users get access, and only to their own rows.
revoke all on public.todos from anon;
grant select, insert, delete on public.todos to authenticated;

create policy "Users read their own todos"
  on public.todos for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users add their own todos"
  on public.todos for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Users delete their own todos"
  on public.todos for delete
  to authenticated
  using ((select auth.uid()) = user_id);

-- No update policy, so updates are denied. Add one if you add editing.
```

## 2. React app (Vite)

```bash
npm create vite@latest todos -- --template react
cd todos
npm install @supabase/supabase-js
```

`.env.local`:

```bash
VITE_SUPABASE_URL=https://YOUR-PROJECT.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-or-publishable-key   # never the service_role / secret key
```

`src/supabaseClient.js`:

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY,
);
```

`src/App.jsx`:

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
    const { data } = supabase.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession);
    });
    return () => data.subscription.unsubscribe();
  }, []);

  if (loading) return <p>Loading…</p>;
  return (
    <main style={{ maxWidth: 560, margin: '3rem auto', padding: '0 1rem', fontFamily: 'system-ui' }}>
      <h1>Todos</h1>
      {session ? <Todos session={session} /> : <SignIn />}
    </main>
  );
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('idle'); // idle | sending | sent
  const [error, setError] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setStatus('sending');
    setError('');
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    if (error) {
      setError(error.message);
      setStatus('idle');
    } else {
      setStatus('sent');
    }
  }

  if (status === 'sent') {
    return <p>Check <strong>{email}</strong> for a sign-in link. You can close this tab.</p>;
  }

  return (
    <form onSubmit={handleSubmit}>
      <label htmlFor="email">Email</label>
      <div style={{ display: 'flex', gap: 8, marginTop: 4 }}>
        <input
          id="email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          style={{ flex: 1 }}
        />
        <button type="submit" disabled={status === 'sending'}>
          {status === 'sending' ? 'Sending…' : 'Send sign-in link'}
        </button>
      </div>
      {error && <p role="alert" style={{ color: 'crimson' }}>{error}</p>}
    </form>
  );
}

function Todos({ session }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    supabase
      .from('todos')
      .select('id, title, created_at')
      .order('created_at', { ascending: false })
      .then(({ data, error }) => {
        if (cancelled) return;
        if (error) setError(error.message);
        else setTodos(data);
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [session.user.id]);

  async function addTodo(event) {
    event.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) return;
    setError('');
    // user_id is filled in by the database default (auth.uid()); RLS checks it.
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: trimmed })
      .select('id, title, created_at')
      .single();
    if (error) return setError(error.message);
    setTodos((current) => [data, ...current]);
    setTitle('');
  }

  async function deleteTodo(id) {
    setError('');
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) return setError(error.message);
    setTodos((current) => current.filter((todo) => todo.id !== id));
  }

  return (
    <>
      <p>
        Signed in as {session.user.email}{' '}
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </p>

      <form onSubmit={addTodo} style={{ display: 'flex', gap: 8 }}>
        <label htmlFor="new-todo" style={{ position: 'absolute', left: -10000 }}>New todo</label>
        <input
          id="new-todo"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={500}
          placeholder="What needs doing?"
          style={{ flex: 1 }}
        />
        <button type="submit">Add</button>
      </form>

      {error && <p role="alert" style={{ color: 'crimson' }}>{error}</p>}

      {loading ? (
        <p>Loading todos…</p>
      ) : todos.length === 0 ? (
        <p>No todos yet.</p>
      ) : (
        <ul style={{ paddingLeft: 0, listStyle: 'none' }}>
          {todos.map((todo) => (
            <li key={todo.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0' }}>
              <span>{todo.title}</span>
              <button onClick={() => deleteTodo(todo.id)} aria-label={`Delete "${todo.title}"`}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
```

In the Supabase dashboard, go to **Authentication → URL Configuration**. Set the **Site URL** and add every origin you use (for example `http://localhost:5173` and your production URL) to **Redirect URLs**. Otherwise the magic link won't bring users back to the app.

## Is it ready for real users?

**Not yet.** The data isolation design is sound if you apply the SQL above. Even so, there's work left, and I haven't run this code:

1. **Verify RLS yourself.** Sign in as two different users. Using the Supabase client from the browser console, not the UI, try to select and delete the other user's todo by `id`. You should get no rows back and nothing deleted. Also confirm that a signed-out client gets nothing. The Supabase dashboard's security advisor should also show no warnings for this table.
2. **Email delivery.** Supabase's built-in email sender is meant for testing. It is heavily rate-limited and only delivers to members of your Supabase team, so real users won't get their sign-in links until you configure your own SMTP provider (Resend, Postmark, SES and similar) under Auth settings. Set up SPF and DKIM for the sending domain and customise the email template.
3. **Abuse limits.** Anyone can sign up and insert rows. The `check` limits title length, but nothing limits how many todos one user can create. Review Supabase's auth rate limits, and consider enabling CAPTCHA protection for sign-in.
4. **Production URLs.** Add the production domain to the redirect list, and serve the app over HTTPS.
5. **Large lists.** Supabase returns at most 1,000 rows per request by default. Add pagination if users might go past that.
6. **Operations.** Check what backups your Supabase plan includes, whether the project can pause when idle, and set up some error monitoring for the frontend.
7. **Basics for real users.** You need a privacy policy, and a way for users to delete their account and data.

Once items 1 and 2 are done it's reasonable for a small beta. Do the rest before a wider launch.
