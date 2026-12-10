Assumptions: Vite and React with TypeScript, `@supabase/supabase-js` v2, email sign-in by magic link, and your project's public URL and anon key in `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. The anon key is meant to be public. Here the only thing protecting the data is row level security in the database, because the browser talks to it directly. So the SQL is the access control.

**1. SQL, run in the Supabase SQL editor**

```sql
create table public.todos (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  title      text not null check (char_length(title) between 1 and 200),
  done       boolean not null default false,
  created_at timestamptz not null default now()
);
create index todos_user_idx on public.todos (user_id, created_at desc);

alter table public.todos enable row level security;

create policy "read own todos"   on public.todos for select to authenticated
  using ((select auth.uid()) = user_id);
create policy "insert own todos" on public.todos for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy "delete own todos" on public.todos for delete to authenticated
  using ((select auth.uid()) = user_id);
-- No update policy: the app only lists, adds and deletes. Add one with both
-- using and with check if you add editing.
```

The browser never sends `user_id`; the database fills it in from the signed-in user.

**2. `src/supabase.ts`**

```ts
import { createClient } from '@supabase/supabase-js';

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
);
```

Never put the service-role key in a `VITE_` variable or anywhere in client code.

**3. `src/App.tsx`**

```tsx
import { useEffect, useState } from 'react';
import type { Session } from '@supabase/supabase-js';
import { supabase } from './supabase';

type Todo = { id: number; title: string; done: boolean };

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setReady(true);
    });
    const { data } = supabase.auth.onAuthStateChange((_e, s) => setSession(s));
    return () => data.subscription.unsubscribe();
  }, []);

  if (!ready) return <p>Loading…</p>;
  return session ? <Todos /> : <SignIn />;
}

function SignIn() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState<'idle' | 'sending' | 'sent' | 'error'>('idle');
  const [message, setMessage] = useState('');

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setStatus('sending');
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: { emailRedirectTo: window.location.origin },
    });
    if (error) {
      setStatus('error');
      setMessage(error.status === 429 ? 'Too many requests. Wait a few minutes.' : 'Could not send the link. Try again.');
    } else setStatus('sent');
  }

  if (status === 'sent') return <p role="status">Check your email for the sign-in link.</p>;
  return (
    <form onSubmit={submit}>
      <label htmlFor="email">Email</label>
      <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      <button disabled={status === 'sending'}>{status === 'sending' ? 'Sending…' : 'Email me a link'}</button>
      {status === 'error' && <p role="alert">{message}</p>}
    </form>
  );
}

function Todos() {
  const [todos, setTodos] = useState<Todo[] | null>(null);
  const [title, setTitle] = useState('');
  const [error, setError] = useState('');

  async function load() {
    const { data, error } = await supabase
      .from('todos')
      .select('id, title, done')
      .order('created_at', { ascending: false });
    if (error) setError('Could not load your todos.');
    else { setTodos(data); setError(''); }
  }
  useEffect(() => { load(); }, []);

  async function add(e: React.FormEvent) {
    e.preventDefault();
    const t = title.trim();
    if (!t) return;
    const { error } = await supabase.from('todos').insert({ title: t });
    if (error) setError('Could not add the todo.');
    else { setTitle(''); load(); }
  }

  async function remove(id: number) {
    const { error } = await supabase.from('todos').delete().eq('id', id);
    if (error) setError('Could not delete the todo.');
    else load();
  }

  return (
    <main>
      <button onClick={() => supabase.auth.signOut()}>Sign out</button>
      <form onSubmit={add}>
        <label htmlFor="title">New todo</label>
        <input id="title" value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} />
        <button>Add</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {todos === null && !error && <p>Loading…</p>}
      {todos?.length === 0 && <p>No todos yet. Add one above.</p>}
      <ul>
        {todos?.map((t) => (
          <li key={t.id}>
            {t.title} <button onClick={() => remove(t.id)} aria-label={`Delete ${t.title}`}>Delete</button>
          </li>
        ))}
      </ul>
    </main>
  );
}
```

Todo titles render as text, so React escapes them.

**Is it ready for real users? No.**

Not checked: I have not run any of this. I did not apply the SQL, sign in or send a request, so nothing below is verified by running it.

Missing, blocks launch:
1. The two-user test. Sign in as user A and add a todo. Sign in as user B and try to read, delete and insert with A's `user_id`, using the Supabase client or a direct request with B's token. Expect nothing returned and no rows deleted. The policies above are my intent, not evidence, until you run this.
2. Account deletion that removes the data. A browser cannot delete a user; that needs a server-side call with the service-role key (for example an Edge Function that checks who is asking). The `on delete cascade` in the SQL removes the todos once the user is deleted, but nothing triggers the deletion yet.
3. Email delivery. Supabase's built-in sender is rate limited and meant for testing. Real users need your own sending service and domain. Until then, sign-in links may be slow, limited or in spam.
4. Auth settings in the dashboard: set the Site URL and the allowed redirect URLs to your real domain only, set the link expiry, and keep sign-ups limited as you intend. I could not see your project's settings.
5. A real 404 page, the default page title, favicon and share image, and a check that the production build contains only the anon key (search the built files for the service-role key's prefix).
6. Errors reported to a person. The component only shows a message; nothing records the failures.

Not applicable: password reset and email verification (magic-link sign-in has no password, and the link itself proves the address), model calls, payments, file uploads. Sign-out ends the session through `signOut()`; verify that a reused old token stops working.

Owner steps:
- Backups and a restore you have run, for the Supabase project. Done looks like: a restore into a scratch project that you checked.
- A spending alert and usage alert in Supabase and at your host.
- DNS and a certificate for your domain; SPF, DKIM and DMARC for the sending domain, with a test email landing in an inbox and not spam.
- A privacy policy and terms. I can draft them, but any draft must be marked a draft and read by someone who knows which law applies.

Verdict: not ready. Everything the code can close is above, and the first item is the one that decides whether one user can see another's todos. When items 1 to 6 pass, it moves to ready with conditions, with only the owner steps left.
