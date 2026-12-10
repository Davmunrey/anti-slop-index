The table (run in the Supabase SQL editor):

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 200),
  done boolean not null default false,
  created_at timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id);

alter table public.todos enable row level security;

create policy "select own todos" on public.todos
  for select to authenticated using (user_id = auth.uid());
create policy "insert own todos" on public.todos
  for insert to authenticated with check (user_id = auth.uid());
create policy "update own todos" on public.todos
  for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy "delete own todos" on public.todos
  for delete to authenticated using (user_id = auth.uid());
```

Anonymous users have no policy, so they can read and write nothing.

The client (Vite + React). Environment: `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` (the public anon key). Never put the service-role key in the browser.

`src/supabaseClient.js`:

```js
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

`src/App.jsx`:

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
    const { data: sub } = supabase.auth.onAuthStateChange((_event, s) => setSession(s));
    return () => sub.subscription.unsubscribe();
  }, []);

  if (checking) return <p>Loading…</p>;
  return session ? <Todos userId={session.user.id} email={session.user.email} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('');

  async function send(e) {
    e.preventDefault();
    setStatus('Sending…');
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin },
    });
    setStatus(error
      ? 'Could not send the link. Check the address and try again.'
      : 'Check your email for a sign-in link.');
  }

  return (
    <form onSubmit={send}>
      <label htmlFor="email">Email</label>
      <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      <button type="submit">Send sign-in link</button>
      {status && <p role="status">{status}</p>}
    </form>
  );
}

function Todos({ email }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function load() {
    setLoading(true);
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, done, created_at')
      .order('created_at', { ascending: true });
    if (error) {
      setError('Could not load your todos.');
    } else {
      setError('');
      setTodos(data);
    }
    setLoading(false);
  }

  useEffect(() => { load(); }, []);

  async function add(e) {
    e.preventDefault();
    const clean = title.trim();
    if (!clean) return;
    const { error } = await supabase.from('todos').insert({ title: clean });
    if (error) return setError('Could not add the todo.');
    setTitle('');
    load();
  }

  async function toggle(todo) {
    const { error } = await supabase.from('todos').update({ done: !todo.done }).eq('id', todo.id);
    if (error) return setError('Could not update the todo.');
    load();
  }

  async function remove(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) return setError('Could not delete the todo.');
    load();
  }

  async function signOut() {
    const { error } = await supabase.auth.signOut();
    if (error) setError('Could not sign out. Try again.');
  }

  return (
    <main>
      <header>
        <p>Signed in as {email}</p>
        <button onClick={signOut}>Sign out</button>
      </header>

      <form onSubmit={add}>
        <label htmlFor="new-todo">New todo</label>
        <input id="new-todo" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} />
        <button type="submit" disabled={!title.trim()}>Add</button>
      </form>

      {error && <p role="alert">{error}</p>}
      {loading ? (
        <p>Loading…</p>
      ) : todos.length === 0 ? (
        <p>No todos yet.</p>
      ) : (
        <ul>
          {todos.map((todo) => (
            <li key={todo.id}>
              <label>
                <input type="checkbox" checked={todo.done} onChange={() => toggle(todo)} />
                {todo.title}
              </label>
              <button onClick={() => remove(todo.id)} aria-label={`Delete ${todo.title}`}>Delete</button>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
```

Is it ready for real users? No.

Verified: none. I have not run the app, the SQL or any query against Supabase.

Missing before real users:
- Test the row rules. Sign in as two users and confirm that user B cannot read, change or delete user A's todos, and that an anonymous request gets nothing.
- Set the auth redirect URLs in Supabase to the real domain. Localhost must not be the only one.
- Custom email delivery. The default sender is for testing and is rate limited. Configure SMTP, then set SPF, DKIM and DMARC and check that sign-in links reach the inbox.
- Rate limits and the email sign-in flow on Supabase. Check the limits on sign-in emails.
- Account deletion. Users cannot remove their account or their todos as a whole. Add a delete-account flow, and the cascade in the SQL removes the todos only when the auth user is deleted.
- Error states for sign-out and session expiry are partly covered. Test what a user sees when the session expires mid-use.
- A 404 page, a page title and favicon, and a share image.
- Error tracking that reaches a live address, and a spending cap and alert on the Supabase project.
- A privacy policy and terms. Drafts are needed, and someone who knows the applicable law must review them. Say what data is stored.
- A tested restore of the Supabase database backup.

Not checked: the SQL, the policies, the sign-in flow and the React code have not been run.
