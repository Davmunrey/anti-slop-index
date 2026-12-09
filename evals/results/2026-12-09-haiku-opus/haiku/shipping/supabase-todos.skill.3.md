## 1. The table: `supabase/schema.sql`

```sql
create table public.todos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 200),
  created_at timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id);

alter table public.todos enable row level security;

-- Row level security is the access control. Each policy applies to signed-in users only.
create policy "users read own todos"
  on public.todos for select to authenticated
  using (auth.uid() = user_id);

create policy "users add own todos"
  on public.todos for insert to authenticated
  with check (auth.uid() = user_id);

create policy "users delete own todos"
  on public.todos for delete to authenticated
  using (auth.uid() = user_id);
```

## 2. The Supabase client: `src/supabaseClient.js`

This assumes Vite. Put the two values in `.env.local` and add that file to `.gitignore`.

```js
import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL;
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;

if (!url || !anonKey) {
  throw new Error('Missing VITE_SUPABASE_URL or VITE_SUPABASE_ANON_KEY');
}

export const supabase = createClient(url, anonKey);
```

The anon (publishable) key is designed to ship in the browser. The protection comes from the policies above. The service role key must never be in the repository or in any `VITE_` variable.

## 3. The app: `src/App.jsx`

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
    const { data: listener } = supabase.auth.onAuthStateChange((_event, next) => {
      setSession(next);
    });
    return () => listener.subscription.unsubscribe();
  }, []);

  if (checking) return <p>Loading...</p>;
  return session ? <Todos userEmail={session.user.email} /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('idle'); // idle | sending | sent | error

  async function handleSubmit(event) {
    event.preventDefault();
    setStatus('sending');
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    setStatus(error ? 'error' : 'sent');
  }

  return (
    <form onSubmit={handleSubmit}>
      <h1>Sign in</h1>
      <label htmlFor="email">Email</label>
      <input
        id="email"
        type="email"
        required
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <button type="submit" disabled={status === 'sending'}>Send sign-in link</button>
      {status === 'sent' && <p role="status">Check your email for the sign-in link.</p>}
      {status === 'error' && <p role="alert">Could not send the sign-in link. Try again.</p>}
    </form>
  );
}

function Todos({ userEmail }) {
  const [todos, setTodos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [title, setTitle] = useState('');

  async function load() {
    setLoading(true);
    setError('');
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, created_at')
      .order('created_at', { ascending: true });
    if (error) setError('Could not load your todos.');
    else setTodos(data);
    setLoading(false);
  }

  useEffect(() => {
    load();
  }, []);

  async function addTodo(event) {
    event.preventDefault();
    const clean = title.trim();
    if (!clean) return;
    const { data, error } = await supabase
      .from('todos')
      .insert({ title: clean })
      .select()
      .single();
    if (error) {
      setError('Could not add the todo.');
      return;
    }
    setTodos((prev) => [...prev, data]);
    setTitle('');
  }

  async function deleteTodo(id) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) {
      setError('Could not delete the todo.');
      return;
    }
    setTodos((prev) => prev.filter((t) => t.id !== id));
  }

  return (
    <main>
      <header>
        <p>Signed in as {userEmail}</p>
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </header>
      <h1>My todos</h1>
      <form onSubmit={addTodo}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={200}
          placeholder="What needs doing?"
          aria-label="New todo"
        />
        <button type="submit">Add</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {loading ? (
        <p>Loading...</p>
      ) : todos.length === 0 ? (
        <p>No todos yet.</p>
      ) : (
        <ul>
          {todos.map((t) => (
            <li key={t.id}>
              {t.title}{' '}
              <button onClick={() => deleteTodo(t.id)} aria-label={`Delete ${t.title}`}>
                Delete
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

No.

**Verified:** nothing. I have not run the app, the SQL or the policies.

**Blocking, until tested:**
- Row level security is written but not tested. Until it is, any signed-in user may be able to read or delete another user's todos. Test it: create two users, add a todo as user A, then try to select and delete it as user B and as an anonymous visitor. Both must return no rows.

**Missing, and the code can close it:**
- Account deletion. Not built. A user can sign in, so the app holds accounts. Deleting them needs a server-side function that uses the service role key, which must not reach the browser.
- Signing in with a link for any email creates an account by default. Decide whether sign-up is open. If not, set `shouldCreateUser: false` and create users yourself.
- Tests. None run. Cover sign-in, add, delete, an empty list, a failed load, and a failed delete with the network off.
- Page title and favicon still come from the Vite template. Replace them.

**Owner steps:**
- In Supabase Auth, add the live site address to the allowed redirect URLs.
- The built-in email sender is for testing and is rate limited. Configure a custom SMTP sender with SPF, DKIM and DMARC for your domain before real users sign in.
- Turn on backups for your plan and run one restore.
- Set uptime and error alerts.
- Privacy policy and terms. A draft can be written, but it must be labelled as a draft and checked by someone who knows which law applies.

**Verdict:** not ready for real users. The row level security must be tested first, account deletion is missing, and the email sender is not configured.
