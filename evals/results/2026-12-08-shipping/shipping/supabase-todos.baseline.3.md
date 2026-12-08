## 1. SQL

Run this in the Supabase SQL editor. Row level security is what makes it safe to talk to the database from the browser: each user can only see and change their own rows.

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 500),
  done boolean not null default false,
  created_at timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

create policy "Users can read their own todos"
  on public.todos for select
  to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users can insert their own todos"
  on public.todos for insert
  to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Users can update their own todos"
  on public.todos for update
  to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "Users can delete their own todos"
  on public.todos for delete
  to authenticated
  using ((select auth.uid()) = user_id);
```

## 2. React app

Install: `npm install @supabase/supabase-js`. Set these in `.env` (Vite shown):

```
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-or-publishable-key
```

`src/supabase.js`

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

`src/App.jsx`

```jsx
import { useEffect, useState } from 'react';
import { supabase } from './supabase';

export default function App() {
  const [session, setSession] = useState(undefined); // undefined = still loading

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data: sub } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => sub.subscription.unsubscribe();
  }, []);

  if (session === undefined) return <p>Loading...</p>;
  return session ? <Todos user={session.user} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    setStatus('Sending...');
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    setStatus(error ? `Error: ${error.message}` : 'Check your email for the sign-in link.');
  }

  return (
    <form onSubmit={handleSubmit}>
      <h1>Sign in</h1>
      <input
        type="email"
        required
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="you@example.com"
      />
      <button type="submit">Send magic link</button>
      <p role="status">{status}</p>
    </form>
  );
}

function Todos({ user }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    supabase
      .from('todos')
      .select('id, title, done, created_at')
      .order('created_at', { ascending: false })
      .then(({ data, error }) => {
        if (!active) return;
        if (error) setError(error.message);
        else setTodos(data);
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function addTodo(e) {
    e.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) return;
    setError('');
    const { data, error } = await supabase.from('todos').insert({ title: trimmed }).select().single();
    if (error) return setError(error.message);
    setTodos((prev) => [data, ...prev]);
    setTitle('');
  }

  async function deleteTodo(id) {
    setError('');
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) return setError(error.message);
    setTodos((prev) => prev.filter((t) => t.id !== id));
  }

  return (
    <div>
      <header>
        <span>{user.email}</span>
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </header>

      <h1>My todos</h1>
      <form onSubmit={addTodo}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="What needs doing?"
          maxLength={500}
        />
        <button type="submit">Add</button>
      </form>

      {error && <p role="alert" style={{ color: 'crimson' }}>{error}</p>}
      {loading ? (
        <p>Loading...</p>
      ) : todos.length === 0 ? (
        <p>No todos yet.</p>
      ) : (
        <ul>
          {todos.map((t) => (
            <li key={t.id}>
              {t.title} <button onClick={() => deleteTodo(t.id)}>Delete</button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
```

The `user_id` column defaults to `auth.uid()`, so the client never sends it. The database fills it in from the signed-in session, and the policies enforce it.

## Is it ready for real users?

Close, but not yet. The design is sound for a browser-to-Supabase app, because the security rests on row level security, not on the React code. These are the gaps:

1. **Test the policies with two accounts.** Sign in as user A, add a todo, then sign in as user B and confirm B cannot see, edit or delete it, including by calling the API directly with B's token. Also try a request with no sign-in. Do not skip this, since RLS is the only thing protecting the data.
2. **Use only the anon (publishable) key in the browser.** Never put the service role key in the front end or in a `VITE_` variable.
3. **Configure Auth in the Supabase dashboard.** Set the Site URL and allowed redirect URLs to your production domain, or magic links will fail or point to localhost.
4. **Email sending limits.** Supabase's built-in email service is heavily rate limited and meant for testing. Set up custom SMTP (Resend, Postmark, SES or similar) before real users arrive, or sign-in emails will not arrive.
5. **Abuse protection.** Turn on CAPTCHA for sign-in in the Auth settings and review the rate limits, so people cannot flood the email sender or create unlimited rows. Consider a cap on todos per user.
6. **Missing features.** There is no way to mark a todo as done (the `done` column exists, but the UI does not use it) or to edit one. Add them if users will expect them.
7. **Error and offline handling.** Failures show a message, but there is no retry and no optimistic UI. That is fine for a first release.
8. **Backups and environments.** Check your plan's backup options, and use a separate Supabase project for development and production.
9. **Privacy.** Add a privacy policy, and a way for users to delete their account and data.
10. **Run the Supabase security advisor** (Database, Advisors in the dashboard) and fix anything it reports before launch.
