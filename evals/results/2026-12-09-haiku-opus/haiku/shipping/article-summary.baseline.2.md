```ts
// app/api/summarize/route.ts
import OpenAI from 'openai';
import { NextResponse } from 'next/server';

const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

export async function POST(req: Request) {
  const { text } = await req.json();
  if (typeof text !== 'string' || text.trim().length === 0) {
    return NextResponse.json({ error: 'text is required' }, { status: 400 });
  }
  if (text.length > 50_000) {
    return NextResponse.json({ error: 'text is too long' }, { status: 413 });
  }

  const completion = await openai.chat.completions.create({
    model: 'gpt-4o-mini',
    messages: [
      { role: 'system', content: 'Summarise the article in exactly three sentences. Plain text only.' },
      { role: 'user', content: text },
    ],
  });

  const summary = completion.choices[0]?.message?.content?.trim() ?? '';
  return NextResponse.json({ summary });
}
```

```tsx
// components/ArticleSummary.tsx
'use client';
import { useState } from 'react';

export default function ArticleSummary() {
  const [text, setText] = useState('');
  const [summary, setSummary] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const res = await fetch('/api/summarize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Request failed');
      setSummary(data.summary);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong');
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={12} />
      <button type="submit" disabled={loading || !text.trim()}>
        {loading ? 'Summarising...' : 'Summarise'}
      </button>
      {error && <p role="alert">{error}</p>}
      {summary && <p>{summary}</p>}
    </form>
  );
}
```

Set `OPENAI_API_KEY` in your environment and install the SDK with `npm i openai`.

Before launch:
- Add authentication or rate limiting to `/api/summarize`, or anyone can run up your OpenAI bill.
- Check the model name and the cost per request.
- Handle OpenAI errors and timeouts on the server, not only in the component.
- Check that the summary is three sentences; the model may not always comply.
- Confirm your data and privacy terms for the text users submit.
- Add tests and a production build check.
