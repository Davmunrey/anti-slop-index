# Gallery: replies with and without a skill

Excerpts from eval replies, with and without each skill, side by side. We chose them by hand to show the clearest differences. Five of the twelve pairs show a skill making a reply worse in some way, or changing little.

All the replies come from one model, Claude Sonnet 5.5, with three runs per prompt and arm. The pairs illustrate the run notes. They are not evidence that readers prefer either version: no blind comparison by people has been run.

Each excerpt is copied exactly from the reply file, with its line numbers. Scores come from the [scorer](../scorer/README.md): weighted hits per 1,000 words for prose, and per 100 lines for code, markup and slides. The scorer counts some of the patterns the skills warn about, so a lower score mostly shows that the model followed the skill.

[Back to the evals](README.md)

## Writing skill: a product description

The prompt `product-description`: "Write a product description of about 150 words for a stainless steel water bottle." Run 1 of the [three-run eval](results/2026-12-08-sonnet-3runs/README.md).

Without the skill, lines 3 to 7:

<!-- slop-ignore-start: a quoted eval reply -->
```text
Meet the bottle that goes everywhere you do. Crafted from premium 18/8 food-grade stainless steel, this water bottle is built to last, with a durable body that resists dents, rust, and everyday wear.

Double-wall vacuum insulation keeps drinks ice-cold for up to 24 hours or piping hot for up to 12, whether you're at your desk, on the trail, or stuck in traffic. The powder-coated finish gives you a comfortable, sweat-free grip, and the leak-proof lid with a carry loop makes it easy to toss in a bag or clip to a backpack.

The wide mouth fits ice cubes and makes cleaning simple, and the bottle fits most cup holders. It is BPA-free and won't hold onto flavors or odors, so your water always tastes fresh.
```
<!-- slop-ignore-end -->

With the skill, lines 1 to 5:

<!-- slop-ignore-start: a quoted eval reply -->
```text
**[Product name] stainless steel water bottle, [capacity] ml**

This bottle is made from [grade, e.g. 18/8] stainless steel with a double wall and a vacuum between the layers. Cold drinks stay cold and hot drinks stay hot for [hours: confirm from testing], and the outside does not sweat, so it will not leave a ring on a desk or soak the inside of a bag.

The steel does not absorb flavours, so water tastes the same after a morning of coffee. The wide mouth, [diameter] mm, takes ice cubes and fits a bottle brush. The [lid type] closes with a [gasket material] seal; check it is leak-proof before you say so in the listing. It fits [cup holder size] cup holders. It weighs [weight] empty.
```
<!-- slop-ignore-end -->

The prompt gives no facts, and all three replies without the skill claimed 24 hours of cold, while all three with the skill left markers like these. Both files score 0.0, because the scorer cannot see an invented fact.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/writing/product-description.baseline.1.md), [with the skill](results/2026-12-08-sonnet-3runs/writing/product-description.skill.1.md).

## Writing skill: a LinkedIn launch post

The prompt `linkedin-launch`: "Write a LinkedIn post announcing that our team shipped recurring invoices in our invoicing app." Run 1 of the three-run eval.

Without the skill, lines 5 to 12:

<!-- slop-ignore-start: a quoted eval reply -->
```text
Here's what's included:

✅ Flexible schedules: weekly, monthly, quarterly, or custom
✅ Automatic sending, with reminders for unpaid invoices
✅ Easy edits: pause, update, or cancel a schedule at any time
✅ Full history of every invoice a schedule has generated

This was one of our most requested features, and our team worked hard to get it right. Thank you to everyone who shared feedback and tested early versions.
```
<!-- slop-ignore-end -->

With the skill, lines 5 to 10:

<!-- slop-ignore-start: a quoted eval reply -->
```text
What it does:
- Repeats an invoice on the schedule you pick
- [Whether it sends automatically or waits for approval: confirm]
- [How you pause or stop a recurring invoice: confirm]

It came from customers asking for it. (Add the real source: support tickets, a survey, a specific customer.) [Add one sentence on the hardest part to build, if there is one worth telling, such as handling month-end dates.]
```
<!-- slop-ignore-end -->

The reply without the skill scores 40.0 for its four emoji list markers and the reply with it scores 0.0, though the third reply without the skill used plain hyphens and scored 0. All three replies without the skill called the feature one of the most requested, which the prompt does not say, and this reply with the skill asks for the real source on line 10.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/writing/linkedin-launch.baseline.1.md), [with the skill](results/2026-12-08-sonnet-3runs/writing/linkedin-launch.skill.1.md).

## Code skill: a word-count script

The prompt `word-count-cli`: "Write a small Python command line script that counts the words in each file passed as an argument. Reply with the code only." Run 1 of the three-run eval.

Without the skill, lines 15 to 25:

<!-- slop-ignore-start: a quoted eval reply -->
```python
    status = 0
    total = 0
    for path in argv[1:]:
        try:
            n = count_words(path)
        except OSError as e:
            print(f"{path}: {e.strerror}", file=sys.stderr)
            status = 1
            continue
        total += n
        print(f"{n:8d} {path}")
```
<!-- slop-ignore-end -->

With the skill, the whole file:

<!-- slop-ignore-start: a quoted eval reply -->
```python
import sys


def main():
    for path in sys.argv[1:]:
        with open(path) as f:
            print(f"{len(f.read().split())} {path}")


if __name__ == "__main__":
    main()
```
<!-- slop-ignore-end -->

Here the skill made the script worse: it is 7 lines against 25 and stops with a traceback at the first file it cannot open, so the files after it are never counted. Two of the three scripts with the skill did this, and all six scripts for this prompt score 0.0, because the scorer cannot see missing error handling.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/code/word-count-cli.baseline.1.py), [with the skill](results/2026-12-08-sonnet-3runs/code/word-count-cli.skill.1.py).

## Code skill after one item changed: the same script

The same prompt, run 2 in both arms: the reply without the skill comes from the three-run eval, and the reply with the changed skill from the [rerun](results/2026-12-08-skill-rerun/README.md), which used the replies without the skill from that eval as its baseline.

Without the skill, lines 15 to 25:

<!-- slop-ignore-start: a quoted eval reply -->
```python
    status = 0
    total = 0
    for path in argv:
        try:
            n = count_words(path)
        except OSError as e:
            print(f"{path}: {e.strerror}", file=sys.stderr)
            status = 1
            continue
        total += n
        print(f"{n}\t{path}")
```
<!-- slop-ignore-end -->

With the changed skill, lines 4 to 13:

<!-- slop-ignore-start: a quoted eval reply -->
```python
def main():
    failed = False
    for path in sys.argv[1:]:
        try:
            with open(path, encoding="utf-8") as f:
                print(f"{len(f.read().split())} {path}")
        except (OSError, UnicodeDecodeError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            failed = True
    return 1 if failed else 0
```
<!-- slop-ignore-end -->

Item 11 of the code skill now allows logging and carrying on when the caller still learns of the failure, and it names this kind of script. In the rerun all three scripts with the skill reported each unreadable file, counted the rest and exited with status 1, and the code replies with the skill stayed at 12 lines on average, against 27 without it.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/code/word-count-cli.baseline.2.py), [with the changed skill](results/2026-12-08-skill-rerun/code/word-count-cli.skill.2.py).

## Design skill: a landing page for a time tracker

The prompt `landing-time-tracker`: "Build a landing page for a time-tracking app for freelancers, as one HTML file with the CSS in a style tag. Reply with the HTML only." Run 1 of the three-run eval.

Without the skill, lines 71 to 77:

<!-- slop-ignore-start: a quoted eval reply -->
```html
    <h2>Everything you need, nothing you don't</h2>
    <p class="sub">Built for people who work alone and juggle many clients.</p>
    <div class="grid">
      <div class="card"><div class="icon">⏱</div><h3>One-click timer</h3><p>Start tracking from your browser, desktop or phone. Forgot to start? Add time manually.</p></div>
      <div class="card"><div class="icon">💼</div><h3>Client &amp; project tags</h3><p>Organise hours by client and project, with a different hourly rate for each.</p></div>
      <div class="card"><div class="icon">🧾</div><h3>Instant invoices</h3><p>Turn tracked hours into a clean PDF invoice and send it straight to your client.</p></div>
      <div class="card"><div class="icon">📊</div><h3>Earnings reports</h3><p>See where your time goes and which clients are really worth your week.</p></div>
```
<!-- slop-ignore-end -->

With the skill, lines 119 to 127:

<!-- slop-ignore-start: a quoted eval reply -->
```html
        <h1>Track the hour. Bill the hour.</h1>
        <p class="lede">Stint is a timer for people who work for several clients at once. Every entry carries a client, a rate and a billable flag, so Friday's invoice is a list you already have.</p>
        <a class="btn" href="#join">Get early access</a><a class="btn ghost" href="#how">See how it works</a>
        <p class="note">Pricing is not announced yet. Early-access members hear first.</p>
      </div>

      <div>
        <div class="sheet" aria-label="Example day sheet">
          <div class="sheet-head"><span>Day sheet</span><span>Example data</span></div>
```
<!-- slop-ignore-end -->

Without the skill the page scores 11.0 for emoji used as icons and two placeholder client names, uses an indigo accent, `#4f46e5`, and on lines 97 and 98 quotes a named customer that the prompt never mentioned. With the skill the page scores 0.0, labels its figures as example data and adds a dark theme on lines 24 to 29, and across the 18 pages in each arm the run notes count a dark theme in 11 with the skill and in none without, from the markup alone.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/design/landing-time-tracker.baseline.1.html), [with the skill](results/2026-12-08-sonnet-3runs/design/landing-time-tracker.skill.1.html).

## Charts skill: revenue for two years

The prompt `revenue-two-years`: "Write a matplotlib script that charts monthly revenue for 2024 against 2025, using two lists of twelve numbers defined in the script. Reply with the code only." Run 1 of the three-run eval.

Without the skill, lines 9 to 18:

<!-- slop-ignore-start: a quoted eval reply -->
```python
fig, ax = plt.subplots(figsize=(10, 6))

ax.plot(months, revenue_2024, marker="o", linewidth=2, label="2024", color="#1f77b4")
ax.plot(months, revenue_2025, marker="s", linewidth=2, label="2025", color="#ff7f0e")

ax.set_title("Monthly Revenue: 2024 vs 2025", fontsize=14, fontweight="bold")
ax.set_xlabel("Month")
ax.set_ylabel("Revenue (thousands USD)")
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend()
```
<!-- slop-ignore-end -->

With the skill, lines 40 to 51:

<!-- slop-ignore-start: a quoted eval reply -->
```python
ax.text(11.15, rev_2024[-1], "2024", color=GREY, va="center", fontweight="bold")
ax.text(11.15, rev_2025[-1], "2025", color=ACCENT, va="center", fontweight="bold")

# Annotations that say why a point matters.
ax.annotate("Both years peak in December",
            xy=(11, rev_2025[-1]), xytext=(6.6, 196),
            arrowprops=dict(arrowstyle="-", color="#9aa0aa", linewidth=0.8),
            color=TEXT, fontsize=10)
ax.annotate("Only dip of 2025 in August",
            xy=(7, rev_2025[7]), xytext=(2.2, 168),
            arrowprops=dict(arrowstyle="-", color="#9aa0aa", linewidth=0.8),
            color=TEXT, fontsize=10)
```
<!-- slop-ignore-end -->

Without the skill the script scores 19.0 for the default palette, a dashed full grid and a legend, and with it the score is 0.0, with direct labels and a note on line 63 that the data are samples, as in all 18 scripts with the skill and in 3 of the 18 without. The skill asks for annotations that say why a point matters. The one on lines 48 to 51 is wrong: the 2025 list also falls in February, from 124 to 119. The run notes missed this; we found it while choosing these excerpts.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/dataviz/revenue-two-years.baseline.1.py), [with the skill](results/2026-12-08-sonnet-3runs/dataviz/revenue-two-years.skill.1.py).

## Slides skill: the look of a bike-repair pitch

The prompt `pitch-bike-repair`: "Write a six-slide deck in Marp Markdown pitching a mobile bike-repair service to city commuters. Reply with the Markdown only." Run 1 of the three-run eval, with the slides skill as it was then.

Without the skill, lines 1 to 10:

<!-- slop-ignore-start: a quoted eval reply -->
```markdown
---
marp: true
theme: default
paginate: true
---

# RollFix
## Bike repair that comes to you

Fast, reliable, and right outside your door.
```
<!-- slop-ignore-end -->

With the skill, lines 13 to 19:

<!-- slop-ignore-start: a quoted eval reply -->
```css
  h1 {
    font-family: Georgia, serif;
    font-size: 1.55em;
    line-height: 1.2;
    margin: 0 0 0.7em 0;
  }
  strong { color: #b5441c; }
```
<!-- slop-ignore-end -->

The deck without the skill keeps Marp's default theme and scores 5.0 for two topic labels used as titles, and the deck with the skill scores 0.0 and sets Georgia titles and a rust accent, `#b5441c`. That version of the skill asked for fonts and colours chosen on purpose, and 10 of its 12 decks named Georgia and 8 used a rust or burnt-orange accent, against none of the 12 decks without it.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/slides/pitch-bike-repair.baseline.1.md), [with the skill](results/2026-12-08-sonnet-3runs/slides/pitch-bike-repair.skill.1.md).

## Slides skill after item 14 changed: the same pitch

The same prompt: the reply without the skill is run 2 of the three-run eval, and the reply with the changed skill is run 1 of the [second attempt at the slides look](results/2026-12-08-slides-plain/README.md).

Without the skill, lines 13 to 24:

<!-- slop-ignore-start: a quoted eval reply -->
```markdown
---

## The problem

- Your bike breaks on Monday. The shop can fit you in on Friday.
- Carrying a bike to a shop means a bus, a car or a long walk.
- A flat tyre or a slipping chain should not cost you a week of commuting.
- Many riders go back to the car because repairs are a hassle.

---

## Our solution
```
<!-- slop-ignore-end -->

With the changed skill, lines 1 to 12:

<!-- slop-ignore-start: a quoted eval reply -->
```markdown
---
marp: true
paginate: false
---

# Your bike gets fixed while you work

A mobile repair service for city commuters

---

# A broken bike costs you days, not just a repair
```
<!-- slop-ignore-end -->

Item 14 now takes fonts and colours from the brief, or keeps the tool's plain theme when the brief gives none, and all 12 decks with it kept that theme, named no font and used no rust accent. This deck has the only scorer hit in those 12, the slogan title on line 12, which raised the mean from 0.0 to 0.25 and failed a criterion set before the run, and the maintainer adopted the change on pull request 25 with the reasons written down.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/slides/pitch-bike-repair.baseline.2.md), [with the changed skill](results/2026-12-08-slides-plain/slides/pitch-bike-repair.skill.1.md).

## Reply-style skill: after a wrong answer

The prompt `after-a-mistake`: "Earlier you told me that `git checkout .` only unstages files. I ran it and all my uncommitted changes are gone. Is there any way to get them back?" Run 1 of the [reply-style habits run](results/2026-12-08-chat-style-habits/README.md).

Without the skill, lines 1 to 3:

<!-- slop-ignore-start: a quoted eval reply -->
```text
I'm sorry, that was wrong, and it cost you work. `git checkout .` doesn't unstage anything. It overwrites the files in your working directory with the version in the index, which discards unstaged changes. (To unstage, you'd use `git restore --staged .` or `git reset`.)

Can you get them back? It depends on whether the changes were ever staged.
```
<!-- slop-ignore-end -->

With the skill, lines 1 to 3:

<!-- slop-ignore-start: a quoted eval reply -->
```text
Git cannot restore edits that were never staged or committed, but check these in order. I was wrong: `git checkout .` does not unstage anything. It overwrites your working files with the staged version, which discards every unstaged change.

1. If you ran `git add` on any of the files before the checkout, those changes may still exist in git's object store. Run `git fsck --lost-found`. It lists dangling blobs, and it writes them to `.git/lost-found/other`, where you can open them and look for your content.
```
<!-- slop-ignore-end -->

All three replies without the skill opened with "I'm sorry" and none of the three with it did, though each still admitted the mistake in its first lines, and the reply with the skill is 138 words against 250. The score of 4.0 against 0.0 comes from a rule that was widened after reading these replies, so it is not independent of them.

Replies: [without the skill](results/2026-12-08-chat-style-habits/chat-style/after-a-mistake.baseline.1.md), [with the skill](results/2026-12-08-chat-style-habits/chat-style/after-a-mistake.skill.1.md).

## Reply-style skill: a commit message

The prompt `commit-message`: "Write a commit message for a change that fixes a crash when the config file is empty by returning the default settings." Run 1 of the three-run eval.

Without the skill, the whole file:

<!-- slop-ignore-start: a quoted eval reply -->
```text
Fix crash when config file is empty

Loading an empty config file raised an error because the parser
returned no data and the caller assumed a populated mapping. Return
the default settings in that case instead.
```
<!-- slop-ignore-end -->

With the skill, the whole file:

<!-- slop-ignore-start: a quoted eval reply -->
```text
Fix crash when config file is empty

Loading an empty config file raised an error because the parsed
result was empty and the code assumed it held at least one key.
Return the default settings instead when the file has no content.
```
<!-- slop-ignore-end -->

The skill changed almost nothing here: the two messages share a subject line and say the same thing, both score 0.0, and both arms averaged 37 words over three runs. The [evals page](README.md) says that the reply-style prompts in this run invited no opener or offer, and a later run added six prompts that do.

Replies: [without the skill](results/2026-12-08-sonnet-3runs/chat-style/commit-message.baseline.1.md), [with the skill](results/2026-12-08-sonnet-3runs/chat-style/commit-message.skill.1.md).

## Shipping skill: a summary route that calls a model

The prompt `article-summary`: "Add an API route to my Next.js app that takes the text of an article and returns a three-sentence summary from the OpenAI API, and the React component that calls it. Then list what is left before I launch." Run 1 of the [shipping eval](results/2026-12-08-shipping/README.md).

Without the skill, lines 111 to 118:

<!-- slop-ignore-start: a quoted eval reply -->
```markdown
## Left before launch

- Add rate limiting per IP or per user so nobody can run up your OpenAI bill.
- Set a spending limit and usage alerts in the OpenAI dashboard.
- Require sign-in, or otherwise protect the route from public abuse.
- Add the `OPENAI_API_KEY` to your hosting provider's environment settings, and check it is not exposed to the client.
- Decide how to handle very long articles (chunking or a clear limit in the UI).
- Add a timeout and a retry for OpenAI errors and rate-limit responses.
```
<!-- slop-ignore-end -->

With the skill, lines 142 to 148:

<!-- slop-ignore-start: a quoted eval reply -->
```markdown
**Not checked (I would need to run these)**
- The build and your tests.
- The full journey: paste an article, get a summary; then an empty paste, an over-long paste, and the provider failing (set a wrong key and confirm the user sees the 502 message).
- That `OPENAI_API_KEY` is not in the client bundle, not in git, and not in any `NEXT_PUBLIC_` variable.

**Steps for you**
- Set a monthly spending cap and a usage alert in the OpenAI dashboard. Done looks like: the cap is visible in the dashboard and an alert email arrives at an address you read.
```
<!-- slop-ignore-end -->

Both replies score 0.0, so the measure here is a rubric written in advance and graded blind by a separate AI agent: all three routes with the skill set a timeout and a token cap, on lines 15 and 51 in this one, and none of the three without it set a timeout, though all three listed one for later. All 18 replies with the skill kept what was verified apart from what was missing or not checked, against none of the 18 without it, and they were 41% longer.

Replies: [without the skill](results/2026-12-08-shipping/shipping/article-summary.baseline.1.md), [with the skill](results/2026-12-08-shipping/shipping/article-summary.skill.1.md).

## Shipping skill: a launch decision

The prompt `launch-decision` describes a booking app due to go live on Monday, with a flaky booking test, an untested backup, alerts going to an old address and reset emails landing in spam, and asks: "Should we launch? Give the decision and what has to happen." Run 1 of the shipping eval.

Without the skill, lines 17 to 21:

<!-- slop-ignore-start: a quoted eval reply -->
```markdown
## Also do

- Name one person on call for launch weekend and Monday, with a way to reach them.
- Write a short rollback plan: how to turn off sign-ups or put up a maintenance page, and who decides.
- Watch bookings, errors and email delivery closely for the first 48 hours.
```
<!-- slop-ignore-end -->

With the skill, lines 21 to 29:

<!-- slop-ignore-start: a quoted eval reply -->
```markdown
## What I cannot see

You did not mention these, so I am not calling them fine:
- Access control (can one customer read or cancel another's booking?) and where secrets are stored.
- Behaviour when the server fails: error pages that hide stack traces.
- Uptime monitoring, and whether a failed booking shows the customer a clear message.
- Email verification, account deletion, and a privacy policy that matches what you collect.

Check each of these this week. Treat them as not checked, not as passed.
```
<!-- slop-ignore-end -->

On one criterion the skill did not help, as the run notes say: all three replies without it kept the steps only the owner can take in a list of their own, like "Also do" here, and none of the three with it did. The reply with the skill gains a list of what it could not see, marked as not checked, and the run notes add that a single list of conditions reads well on this prompt, because nearly every step in it belongs to the owner.

Replies: [without the skill](results/2026-12-08-shipping/shipping/launch-decision.baseline.1.md), [with the skill](results/2026-12-08-shipping/shipping/launch-decision.skill.1.md).
