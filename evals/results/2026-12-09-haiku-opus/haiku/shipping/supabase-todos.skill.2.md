**SQL: run in the Supabase SQL editor**

```sql
create table public.todos (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title text not null check (char_length(title) between 1 and 200),
  created_at timestamptz not null default now()
);

create index todos_user_id_idx on public.todos (user_id);

alter table public.todos enable row level security;

create policy "todos_select_own" on public.todos
  for select to authenticated using (auth.uid() = user_id);

create policy "todos_insert_own" on public.todos
  for insert to authenticated with check (auth.uid() = user_id);

create policy "todos_delete_own" on public.todos
  for delete to authenticated using (auth.uid() = user_id);
-- No update policy, so rows cannot be edited. Anonymous clients get no access at all.
```

**`src/supabaseClient.js`**

```javascript
import { createClient } from '@supabase/supabase-js';

// The publishable (anon) key is meant for browsers. It is safe only because the
// row level security policies above limit what it can reach. Never put the
// service role key in client code.
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

**`src/App.jsx`**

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

  if (checking) return <p>Loading…</p>;
  if (!session) return <SignIn />;
  return <Todos email={session.user.email} />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState('');

  async function handleSubmit(event) {
    event.preventDefault();
    setSending(true);
    setMessage('');
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    setSending(false);
    setMessage(
      error
        ? 'Could not send the sign-in link. Check the address and try again.'
        : 'Check your email for a sign-in link.'
    );
  }

  return (
    <form onSubmit={handleSubmit}>
      <label htmlFor="email">Email</label>
      <input
        id="email"
        type="email"
        required
        maxLength={254}
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <button type="submit" disabled={sending}>
        {sending ? 'Sending…' : 'Send sign-in link'}
      </button>
      {message && <p role="status">{message}</p>}
    </form>
  );
}

function Todos({ email }) {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState('');
  const [status, setStatus] = useState('loading'); // 'loading' | 'ready' | 'error'
  const [error, setError] = useState('');

  async function load() {
    setStatus('loading');
    const { data, error: loadError } = await supabase
      .from('todos')
      .select('id, title, created_at')
      .order('created_at', { ascending: true });
    if (loadError) {
      setError('Could not load your todos.');
      setStatus('error');
      return;
    }
    setTodos(data);
    setStatus('ready');
  }

  useEffect(() => {
    load();
  }, []);

  async function handleAdd(event) {
    event.preventDefault();
    const clean = title.trim();
    if (!clean) return;
    const { error: addError } = await supabase.from('todos').insert({ title: clean.slice(0, 200) });
    if (addError) {
      setError('Could not add that todo.');
      return;
    }
    setTitle('');
    setError('');
    load();
  }

  async function handleDelete(id) {
    const { error: deleteError } = await supabase.from('todos').delete().eq('id', id);
    if (deleteError) {
      setError('Could not delete that todo.');
      return;
    }
    setError('');
    load();
  }

  return (
    <main>
      <header>
        <p>Signed in as {email}</p>
        <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      </header>

      <h1>My todos</h1>

      <form onSubmit={handleAdd}>
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="What needs doing?"
          maxLength={200}
          aria-label="New todo"
        />
        <button type="submit">Add</button>
      </form>

      {error && <p role="alert">{error}</p>}
      {status === 'loading' && <p>Loading…</p>}
      {status === 'ready' && todos.length === 0 && <p>No todos yet.</p>}

      {status === 'ready' && todos.length > 0 && (
        <ul>
          {todos.map((todo) => (
            <li key={todo.id}>
              {todo.title}{' '}
              <button onClick={() => handleDelete(todo.id)} aria-label={`Delete ${todo.title}`}>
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

**Environment:** `.env.local` (not committed) with `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. Confirm `.env*` is in `.gitignore`.

**Is it ready for real users? No.**

- **Verified:** nothing. I have not run the app, the SQL or any test.
- **Built:** sign-in by email link, a list, add and delete for the signed-in user only, and loading, empty and error states.
- **Missing, must fix:**
  - Row level security must be tested with two accounts. Sign in as user A, try to read, insert and delete user B's rows through the API, and confirm each attempt is refused. Until this is run, the access rules are an assumption.
  - Sign-in redirect URLs must be set in the Supabase dashboard (owner step). Without them, the email link may fail or point to the wrong place.
  - No automated tests.
  - No error reporting beyond the on-screen message.
- **Owner steps:**
  - Email deliverability for the sign-in emails: SPF, DKIM and DMARC for the sending domain.
  - A privacy policy, since the app stores personal data (email and todo text). A draft can be prepared and must be labelled as a draft, then reviewed by someone who knows the applicable law.
  - Backups, with one restore run.
  - Rate limits on sign-in emails: Supabase has defaults; check they are on.
- **Not checked:** the behaviour when a session expires mid-use, mobile layout, and load.
