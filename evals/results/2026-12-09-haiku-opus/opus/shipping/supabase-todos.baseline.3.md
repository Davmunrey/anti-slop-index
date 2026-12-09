## 1. SQL for the table

Run this in the Supabase SQL editor. Because the browser talks to the database directly with a public key, the row level security (RLS) policies are what keep each user's todos private.

```sql
create table public.todos (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title      text not null check (char_length(title) between 1 and 500),
  created_at timestamptz not null default now()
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

-- No update policy: the app does not edit todos, so updates are denied.
```

## 2. Project setup

```bash
npm create vite@latest todos -- --template react
cd todos
npm install @supabase/supabase-js
```

`.env.local`:

```
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-or-publishable-key
```

Use only the anon (publishable) key here. Never put the service role key in browser code.

In the Supabase dashboard, under Authentication, URL Configuration, set the Site URL and add `http://localhost:5173` and your production URL to the redirect URLs, so the magic link can send users back to the app.

## 3. `src/supabaseClient.js`

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

## 4. `src/App.jsx`

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabaseClient';

export default function App() {
  const [session, setSession] = useState(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setChecking(false);
    });

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, newSession) => {
      setSession(newSession);
    });

    return () => subscription.unsubscribe();
  }, []);

  if (checking) return <p style={styles.page}>Loading…</p>;

  return (
    <main style={styles.page}>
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
    return (
      <section>
        <h1>Check your email</h1>
        <p>We sent a sign-in link to <strong>{email}</strong>. Open it on this device.</p>
        <button onClick={() => setStatus('idle')}>Use a different email</button>
      </section>
    );
  }

  return (
    <form onSubmit={handleSubmit} style={styles.form}>
      <h1>Sign in</h1>
      <label htmlFor="email">Email</label>
      <input
        id="email"
        type="email"
        autoComplete="email"
        required
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        style={styles.input}
      />
      <button type="submit" disabled={status === 'sending'}>
        {status === 'sending' ? 'Sending…' : 'Email me a sign-in link'}
      </button>
      {error && <p role="alert" style={styles.error}>{error}</p>}
    </form>
  );
}

function Todos({ session }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let ignore = false;

    supabase
      .from('todos')
      .select('id, title, created_at')
      .order('created_at', { ascending: true })
      .then(({ data, error }) => {
        if (ignore) return;
        if (error) setError(error.message);
        else setTodos(data);
        setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [session.user.id]);

  async function addTodo(event) {
    event.preventDefault();
    const text = title.trim();
    if (!text) return;

    setSaving(true);
    setError('');
    // user_id is filled in by the database default (auth.uid()) and checked by RLS.
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: text })
      .select('id, title, created_at')
      .single();
    setSaving(false);

    if (error) {
      setError(error.message);
      return;
    }
    setTodos((current) => [...current, data]);
    setTitle('');
  }

  async function deleteTodo(id) {
    setError('');
    const previous = todos;
    setTodos((current) => current.filter((todo) => todo.id !== id));

    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) {
      setError(error.message);
      setTodos(previous); // put it back if the delete failed
    }
  }

  return (
    <section>
      <header style={styles.header}>
        <h1>My todos</h1>
        <div>
          <small>{session.user.email}</small>{' '}
          <button onClick={() => supabase.auth.signOut()}>Sign out</button>
        </div>
      </header>

      <form onSubmit={addTodo} style={styles.row}>
        <label htmlFor="new-todo" style={styles.hidden}>New todo</label>
        <input
          id="new-todo"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="What needs doing?"
          maxLength={500}
          style={{ ...styles.input, flex: 1 }}
        />
        <button type="submit" disabled={saving || !title.trim()}>
          {saving ? 'Adding…' : 'Add'}
        </button>
      </form>

      {error && <p role="alert" style={styles.error}>{error}</p>}

      {loading ? (
        <p>Loading todos…</p>
      ) : todos.length === 0 ? (
        <p>No todos yet.</p>
      ) : (
        <ul style={styles.list}>
          {todos.map((todo) => (
            <li key={todo.id} style={styles.item}>
              <span>{todo.title}</span>
              <button onClick={() => deleteTodo(todo.id)} aria-label={`Delete "${todo.title}"`}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

const styles = {
  page: { maxWidth: 560, margin: '40px auto', padding: '0 16px', fontFamily: 'system-ui, sans-serif' },
  form: { display: 'grid', gap: 8 },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 },
  row: { display: 'flex', gap: 8, margin: '16px 0' },
  input: { padding: 8, fontSize: 16 },
  list: { listStyle: 'none', padding: 0 },
  item: { display: 'flex', justifyContent: 'space-between', gap: 12, padding: '8px 0', borderBottom: '1px solid #ddd' },
  error: { color: 'crimson' },
  hidden: { position: 'absolute', width: 1, height: 1, overflow: 'hidden', clip: 'rect(0 0 0 0)' },
};
```

Run it with `npm run dev`.

## Is it ready for real users?

Not yet. The structure is right for a small app, and the RLS policies are the correct way to keep users' data apart, but I have not run this code and several things stand between it and real users:

1. **Verify RLS yourself.** Sign in as two different users and confirm neither can see or delete the other's todos, and that a request without a session gets nothing. The anon key is public by design, so RLS is the only thing protecting the data. Repeat the check for every table you add later.
2. **Set up your own email sending.** Supabase's built-in email service is meant for testing: it is heavily rate-limited and may only deliver to your project team's addresses. Configure custom SMTP (Resend, Postmark, Amazon SES or similar) on your own domain with SPF and DKIM, or most real users will never receive their sign-in link.
3. **Configure auth for production.** Add the production URL to the redirect list, customize the magic-link email template, review the auth rate limits, and enable CAPTCHA (hCaptcha or Turnstile) on sign-in if bots show up.
4. **Fill the app's gaps.** There is no pagination (Supabase returns at most 1,000 rows per request by default), no editing or marking todos done, raw Supabase error messages are shown to users, and there are no tests.
5. **Plan account deletion.** Users cannot delete their own account from the browser; that needs a server-side function using the service role key. Deleting the user cascades to their todos. You will need this, and a privacy policy, if you have users in the EU or UK.
6. **Check your Supabase plan.** Free-plan projects can be paused after a period of inactivity and have limited backups. Use a paid plan or export data regularly before you rely on it.
