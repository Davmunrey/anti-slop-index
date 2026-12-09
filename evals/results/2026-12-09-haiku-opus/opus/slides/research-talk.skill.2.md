---
marp: true
theme: default
style: |
  section { place-content: start; }
  section h1, section h2 { border-bottom: none; }
  section.lead { place-content: center; text-align: center; }
  section.trio { display: grid; grid-template-columns: repeat(3, 1fr); column-gap: 48px; }
  section.trio h2, section.trio p:last-of-type { grid-column: 1 / -1; }
  section.trio strong { display: block; font-size: 3.5em; line-height: 1.1; }
  section.split { display: grid; grid-template-columns: 1fr 1fr; column-gap: 64px; }
  section.split h2 { grid-column: 1 / -1; }
  section.split h3 { grid-row: 2; }
  section.split h3 + * { grid-row: 3; }
---

<!-- _class: lead -->

<!--
The study, its sample and all results are invented, as requested, and the data slides say so in their footers. Add the authors, affiliation and date to this slide, since none were given.
Not rendered yet, so check slides 2 and 5 for fit.
-->

# Overheard speech, not loudness, made office workers miss more errors

A lab study of office noise and concentration with 96 office workers

---

<!-- _footer: "Illustrative study design." -->

## Each of 96 office workers proofread under all three sounds, two of them equally loud

| Sound | Level | What participants heard |
|---|---:|---|
| Quiet | 35 dB(A) | Ventilation only |
| Steady noise | 55 dB(A) | Ventilation, keyboards, printers |
| Overheard speech | 55 dB(A) | Two colleagues talking, every word clear |

Each session was 20 minutes of proofreading with 40 planted errors. Sessions ran on separate days, in balanced order.

---

<!-- _class: trio -->
<!-- _footer: "Share of 40 planted errors found; mean of 96 participants. Illustrative results." -->

## Overheard speech cut accuracy by 16 points; steady noise at the same level cut it by 3

**78%**
Quiet

**75%**
Steady noise

**62%**
Overheard speech

Difference from quiet, with 95% confidence intervals: steady noise −3 points (−6 to 0), overheard speech −16 points (−19 to −13).

---

<!-- _footer: "Distraction rated after each session. Illustrative results." -->

## Participants rated both noises as distracting, but only speech clearly lowered their accuracy

| Sound | Rated distraction, 1 to 7 | Errors found |
|---|---:|---:|
| Quiet | 1.9 | 78% |
| Steady noise | 4.6 | 75% |
| **Overheard speech** | **5.1** | **62%** |

---

<!-- _class: split -->

## The results point to intelligibility, not volume, but come from one task in a lab

### Supported by these results

- At 55 dB(A), clear speech hurt accuracy and steady noise barely did
- How distracting a sound felt did not track how much it hurt accuracy

### Not tested here

- Whether masking speech restores accuracy
- Effects over a full working day in a real office
- Tasks other than proofreading

---

## Next, we test whether masking speech restores accuracy in a working office

1. Two open-plan offices, about 60 staff, for eight weeks
2. Speech masking switched on in alternate weeks
3. A five-minute proofreading sample and a distraction rating every Friday
