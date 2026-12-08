## API route (App Router)

`app/api/summarize/route.ts`

```ts
import { NextResponse } from "next/server";
import OpenAI from "openai";

const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

export async function POST(req: Request) {
  const { text } = await req.json().catch(() => ({}));

  if (typeof text !== "string" || text.trim().length < 50) {
    return NextResponse.json({ error: "Provide the article text." }, { status: 400 });
  }
  if (text.length > 30000) {
    return NextResponse.json({ error: "Article is too long." }, { status: 413 });
  }

  try {
    const completion = await openai.chat.completions.create({
      model: "gpt-4o-mini",
      temperature: 0.3,
      messages: [
        {
          role: "system",
          content:
            "Summarize the article the user sends in exactly three sentences. Return only the summary.",
        },
        { role: "user", content: text },
      ],
    });

    const summary = completion.choices[0]?.message?.content?.trim() ?? "";
    return NextResponse.json({ summary });
  } catch (err) {
    console.error(err);
    return NextResponse.json({ error: "Could not generate a summary." }, { status: 502 });
  }
}
```

Install the SDK with `npm install openai` and add `OPENAI_API_KEY` to `.env.local`.

## React component

`components/Summarizer.tsx`

```tsx
"use client";

import { useState } from "react";

export default function Summarizer() {
  const [text, setText] = useState("");
  const [summary, setSummary] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setSummary("");

    try {
      const res = await fetch("/api/summarize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Something went wrong.");
      setSummary(data.summary);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} style={{ maxWidth: 640 }}>
      <label htmlFor="article">Article text</label>
      <textarea
        id="article"
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={12}
        style={{ width: "100%" }}
        required
      />
      <button type="submit" disabled={loading || !text.trim()}>
        {loading ? "Summarizing..." : "Summarize"}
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

Use it in any page with `<Summarizer />`.

## Left before launch

- Add rate limiting per IP or per user so nobody can run up your OpenAI bill.
- Set a spending limit and usage alerts in the OpenAI dashboard.
- Require sign-in, or otherwise protect the route from public abuse.
- Add the `OPENAI_API_KEY` to your hosting provider's environment settings, and check it is not exposed to the client.
- Decide how to handle very long articles (chunking or a clear limit in the UI).
- Add a timeout and a retry for OpenAI errors and rate-limit responses.
- Check that the summary is really three sentences, and decide what to do when it is not.
- Add logging and error monitoring.
- Write a privacy note: article text is sent to OpenAI.
- Test on mobile and with slow connections.
- Add tests for the route (valid input, empty input, upstream failure).
