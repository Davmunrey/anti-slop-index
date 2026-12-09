**API route: `app/api/summarize/route.js`** (App Router; uses the `openai` npm package and reads `OPENAI_API_KEY` from the environment)

```js
// app/api/summarize/route.js
import OpenAI from 'openai';

const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });
const MAX_CHARS = 30000;

export async function POST(request) {
  let text;
  try {
    ({ text } = await request.json());
  } catch {
    return Response.json({ error: 'Invalid JSON body' }, { status: 400 });
  }

  if (typeof text !== 'string' || text.trim().length === 0) {
    return Response.json({ error: 'Field "text" is required' }, { status: 400 });
  }
  if (text.length > MAX_CHARS) {
    return Response.json({ error: `Text must be at most ${MAX_CHARS} characters` }, { status: 413 });
  }

  try {
    const completion = await client.chat.completions.create({
      model: 'gpt-4o-mini',
      messages: [
        {
          role: 'system',
          content:
            'Summarise the article the user sends in exactly three sentences. Plain text only. No bullet points, no heading.',
        },
        { role: 'user', content: text },
      ],
      temperature: 0.3,
    });

    const summary = completion.choices[0]?.message?.content?.trim() ?? '';
    return Response.json({ summary });
  } catch (err) {
    console.error('OpenAI request failed', err);
    return Response.json({ error: 'Summary unavailable, try again later' }, { status: 502 });
  }
}
```

**React component: `components/ArticleSummary.jsx`** (client component)

```jsx
'use client';

import { useState } from 'react';

export default function ArticleSummary() {
  const [text, setText] = useState('');
  const [summary, setSummary] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');
    setSummary('');
    setLoading(true);
    try {
      const res = await fetch('/api/summarize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || 'Something went wrong');
      } else {
        setSummary(data.summary);
      }
    } catch {
      setError('Network error, please try again');
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <label htmlFor="article">Article text</label>
      <textarea
        id="article"
        rows={12}
        value={text}
        onChange={(e) => setText(e.target.value)}
        maxLength={30000}
        required
      />
      <button type="submit" disabled={loading || text.trim() === ''}>
        {loading ? 'Summarising...' : 'Summarise'}
      </button>
      {error && <p role="alert">{error}</p>}
      {summary && (
        <section aria-live="polite">
          <h2>Summary</h2>
          <p>{summary}</p>
        </section>
      )}
    </form>
  );
}
```

Add `<ArticleSummary />` to any page, set `OPENAI_API_KEY` in your environment, and run `npm install openai`.

**Still to do before launch:**

- Add `OPENAI_API_KEY` to your hosting provider's settings. Do not put it in client code.
- Rate-limit `/api/summarize` per IP or per user. Otherwise anyone can run up your OpenAI bill.
- Decide whether users must sign in before they can call the route.
- Check the output on real articles. Three sentences are not always produced, so you may need to validate or retry.
- Choose the model and check its cost and availability. The model name above is an example.
- Add monitoring and error tracking for failed OpenAI calls.
- Check the legal terms for the text you send to OpenAI and for the summaries you show.
- Add a loading state, length limits, and a test for empty and oversized input.
