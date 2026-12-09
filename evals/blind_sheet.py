#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build a blind comparison sheet from an eval run, and count the answers people give.

    python3 evals/blind_sheet.py evals/results/2026-12-08-sonnet-3runs --out blind/
    python3 evals/blind_sheet.py evals/results/2026-12-08-sonnet-3runs --domain writing --run 2
    python3 evals/blind_sheet.py --tally blind/key.json answers/*.csv
    python3 evals/blind_sheet.py --tally evals/compare.json answers/*

The first form writes two files. blind/sheet.html shows each prompt with its
two replies side by side, as A and B in a random order, and asks one question:
which would you rather receive? A rater answers on the page and saves a CSV.
blind/key.json says which reply came with the skill. Keep it away from raters.

HTML replies are shown rendered, in a sandbox that keeps their scripts off the
sheet. Every other reply is shown as text. Chart scripts in Python need to be
run before anyone can judge them, so they are left out unless you pass
--with-code-charts. The tally prints every answer and its reason, then the
totals.

The comparison page on the project site, docs/compare/, is built from the
replies that evals/compare.json names. It needs no key: each reply is known by
the first ten characters of the SHA-256 of its file, and a rater's answers name
the replies they were shown. Answers pasted into an issue can be saved as they
are and tallied against evals/compare.json. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = ROOT / "evals" / "prompts"
COMPARE_CONFIG = ROOT / "evals" / "compare.json"
REPLY = re.compile(r"^(?P<id>.+)\.(?P<arm>baseline|skill)\.(?P<run>\d+)\.(?P<ext>\w+)$")
CHOICES = ("A", "B", "none")
HEADER = re.compile(r'^\s*"?rater"?\s*,')


def prompt_texts() -> dict[tuple[str, str], str]:
    texts = {}
    for path in PROMPTS_DIR.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data["prompts"]:
            texts[(data["domain"], item["id"])] = item["prompt"]
    return texts


def find_pairs(folder: Path, domains: set[str], runs: set[int], code_charts: bool) -> list[dict]:
    """Every prompt and run that has a reply from both arms."""
    found: dict[tuple, dict] = defaultdict(dict)
    for path in sorted(folder.glob("*/*")):
        match = REPLY.match(path.name)
        domain = path.parent.name
        if not match or (domains and domain not in domains) or int(match["run"]) not in runs:
            continue
        if domain == "dataviz" and match["ext"] == "py" and not code_charts:
            continue
        found[(domain, match["id"], int(match["run"]))][match["arm"]] = path
    return [{"domain": d, "prompt_id": p, "run": r, "files": arms}
            for (d, p, r), arms in sorted(found.items()) if set(arms) == {"baseline", "skill"}]


def reply_id(path: Path) -> str:
    """How the comparison page names a reply: it says nothing about the arm."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def compare_pairs(config_path: Path = COMPARE_CONFIG) -> list[dict]:
    """The pairs on the comparison page: one run of each prompt in the areas the config names.

    A pair needs a reply from both arms. Chart scripts are left out, because someone has to
    run them before they can be judged. Two identical replies cannot be told apart by their
    ids, so a pair whose replies are identical is left out too.
    """
    config = json.loads(config_path.read_text(encoding="utf-8"))
    run, pairs = int(config["run"]), []
    for area in config["areas"]:
        domain, found = area["domain"], defaultdict(dict)
        for arm in ("baseline", "skill"):
            for path in sorted((ROOT / area[arm] / domain).glob(f"*.{arm}.{run}.*")):
                match = REPLY.match(path.name)
                if match:
                    found[match["id"]][arm] = path
        for prompt, files in sorted(found.items()):
            if set(files) != {"baseline", "skill"}:
                continue
            if domain == "dataviz" and any(p.suffix == ".py" for p in files.values()):
                continue
            ids = {arm: reply_id(path) for arm, path in files.items()}
            if ids["baseline"] == ids["skill"]:
                continue
            pairs.append({"domain": domain, "prompt": prompt, "files": files, "ids": ids})
    return pairs


def answer_rows(path: Path) -> list[dict]:
    """The CSV rows in an answer file. The file may be a saved issue: the rows start at the
    header line, whose first field is rater, quoted or not, and stop at a code fence."""
    lines = path.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff").splitlines()
    start = next((i for i, line in enumerate(lines) if HEADER.match(line)), None)
    if start is None:
        return []
    body = []
    for line in lines[start:]:
        if line.strip().startswith(("```", "~~~")):
            break
        body.append(line.strip())
    return list(csv.DictReader(body))


def reply_block(path: Path, label: str) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix in (".html", ".htm"):
        # No allow-same-origin: the reply's scripts run, but cannot read the sheet or its answers.
        body = (f'<iframe title="Reply {label}" sandbox="allow-scripts" '
                f'srcdoc="{html.escape(text, quote=True)}"></iframe>')
    else:
        kind = "text" if path.suffix in (".md", ".txt") else "code"
        body = f'<pre class="{kind}">{html.escape(text)}</pre>'
    return f'<div class="reply"><h3>{label}</h3>{body}</div>'


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Which reply would you rather receive?</title>
<style>
:root {{ color-scheme: light dark; --line: #8884; }}
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 110rem; margin: 0 auto; padding: 1rem 1.5rem 4rem; }}
header p {{ max-width: 46rem; }}
section {{ border-top: 1px solid var(--line); padding: 1.5rem 0; }}
.prompt {{ font-style: italic; max-width: 60rem; }}
.pair {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }}
@media (max-width: 50rem) {{ .pair {{ grid-template-columns: 1fr; }} }}
.stacked .pair {{ grid-template-columns: 1fr; }}
.reply {{ min-width: 0; }}
.reply h3 {{ margin: 0 0 .25rem; }}
pre.text {{ font-family: inherit; }}
pre {{ white-space: pre-wrap; overflow-wrap: anywhere; border: 1px solid var(--line); padding: .75rem; max-height: 36rem; overflow: auto; margin: 0; }}
iframe {{ width: 100%; height: 36rem; border: 1px solid var(--line); background: #fff; }}
fieldset {{ border: 0; padding: 0; margin: 1rem 0 0; display: flex; gap: 1.5rem; flex-wrap: wrap; align-items: center; }}
textarea {{ width: 100%; max-width: 46rem; display: block; margin-top: .5rem; font: inherit; }}
button {{ font: inherit; padding: .5rem 1rem; }}
:focus-visible {{ outline: 3px solid Highlight; outline-offset: 2px; }}
.visually-hidden {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
footer {{ position: sticky; bottom: 0; background: Canvas; border-top: 1px solid var(--line); padding: .75rem 0; display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; }}
</style>
</head>
<body>
<header>
<h1>Which reply would you rather receive?</h1>
<p>Each section shows one request and two replies to it, A and B. They come from the same model. The order is random, and nothing on this page says how the two were made. For each pair, pick the reply you would rather receive, or no preference, and write one line on why. Your answers stay in this browser until you save them.</p>
<p><label>Your initials or a nickname <input id="rater" autocomplete="off"></label></p>
<p><label><input type="checkbox" id="stack"> Show the two replies one above the other, at full width</label></p>
</header>
<main>
{sections}
</main>
<footer>
<button type="button" id="save">Save my answers as a CSV file</button>
<span id="count" aria-live="polite"></span>
</footer>
<script>
const pairs = {pair_ids};
const store = "blind-sheet-" + {sheet_id};
const saved = JSON.parse(localStorage.getItem(store) || "{{}}");
function update() {{
  const done = pairs.filter(p => document.querySelector(`input[name="${{p}}"]:checked`)).length;
  document.getElementById("count").textContent = `${{done}} of ${{pairs.length}} answered`;
}}
function remember() {{
  const state = {{rater: document.getElementById("rater").value}};
  for (const p of pairs) {{
    const picked = document.querySelector(`input[name="${{p}}"]:checked`);
    state[p] = {{choice: picked ? picked.value : "", reason: document.getElementById("why-" + p).value}};
  }}
  localStorage.setItem(store, JSON.stringify(state));
  update();
}}
document.getElementById("rater").value = saved.rater || "";
for (const p of pairs) {{
  const s = saved[p] || {{}};
  if (s.choice) document.querySelector(`input[name="${{p}}"][value="${{s.choice}}"]`).checked = true;
  document.getElementById("why-" + p).value = s.reason || "";
}}
document.addEventListener("input", remember);
document.getElementById("stack").addEventListener("change", e => document.body.classList.toggle("stacked", e.target.checked));
document.getElementById("save").addEventListener("click", () => {{
  const cell = v => '"' + String(v).replace(/"/g, '""') + '"';
  const rater = document.getElementById("rater").value.trim() || "anonymous";
  const rows = [["rater", "pair", "choice", "reason"]];
  for (const p of pairs) {{
    const picked = document.querySelector(`input[name="${{p}}"]:checked`);
    rows.push([rater, p, picked ? picked.value : "", document.getElementById("why-" + p).value.trim()]);
  }}
  const blob = new Blob([rows.map(r => r.map(cell).join(",")).join("\\n") + "\\n"], {{type: "text/csv"}});
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `answers-${{rater.replace(/[^\\w-]+/g, "_")}}.csv`;
  link.click();
}});
update();
</script>
</body>
</html>
"""


def build(folder: Path, out: Path, domains: set[str], runs: set[int], seed: int, code_charts: bool) -> int:
    pairs = find_pairs(folder, domains, runs, code_charts)
    if not pairs:
        print(f"no prompt in {folder} has replies from both arms for the chosen areas and runs")
        return 1
    rng = random.Random(seed)
    rng.shuffle(pairs)
    texts = prompt_texts()
    sections, key = [], {"source": str(folder), "seed": seed, "pairs": {}}
    for n, pair in enumerate(pairs, 1):
        pid = f"P{n:02d}"
        order = ["baseline", "skill"]
        rng.shuffle(order)
        key["pairs"][pid] = {"domain": pair["domain"], "prompt": pair["prompt_id"], "run": pair["run"],
                             "A": order[0], "B": order[1],
                             "files": {arm: str(pair["files"][arm]) for arm in order}}
        request = texts.get((pair["domain"], pair["prompt_id"]), "(prompt text not found)")
        choices = "".join(
            f'<label><input type="radio" name="{pid}" value="{c}"> '
            f'{"No preference" if c == "none" else "I would rather receive " + c}</label>'
            for c in CHOICES)
        sections.append(
            f'<section aria-labelledby="h-{pid}"><h2 id="h-{pid}">Pair {n} of {len(pairs)}</h2>'
            f'<p class="prompt">{html.escape(request)}</p>'
            f'<div class="pair">{reply_block(pair["files"][order[0]], "A")}'
            f'{reply_block(pair["files"][order[1]], "B")}</div>'
            f'<fieldset><legend class="visually-hidden">Your choice for pair {n}</legend>{choices}</fieldset>'
            f'<label for="why-{pid}">One line on why</label><textarea id="why-{pid}" rows="2"></textarea>'
            f'</section>')
    out.mkdir(parents=True, exist_ok=True)
    page = PAGE.format(sections="\n".join(sections), pair_ids=json.dumps(list(key["pairs"])),
                       sheet_id=json.dumps(f"{folder.name}-{seed}"))
    (out / "sheet.html").write_text(page, encoding="utf-8")
    (out / "key.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    print(f"{len(pairs)} pairs. Give raters {out / 'sheet.html'}. Keep {out / 'key.json'} to yourself.")
    return 0


def key_rows(key_path: Path, answer_files: list[Path]) -> tuple[list[tuple], list[str]]:
    """Answers given on a sheet built with --out, mapped back through its key.json."""
    key = json.loads(key_path.read_text(encoding="utf-8"))["pairs"]
    rows, problems = [], []
    for path in answer_files:
        for row in answer_rows(path):
            pair, choice = row.get("pair", ""), row.get("choice", "")
            if pair not in key:
                problems.append(f"{path.name}: unknown pair {pair!r}")
            elif choice not in CHOICES:
                if choice:
                    problems.append(f"{path.name}: {pair} has choice {choice!r}")
            else:
                arm = "no preference" if choice == "none" else key[pair][choice]
                rows.append((key[pair]["domain"], key[pair]["prompt"], pair, row.get("rater", ""),
                             arm, " ".join(row.get("reason", "").split()), choice))
    return rows, problems


def page_rows(config_path: Path, answer_files: list[Path]) -> tuple[list[tuple], list[str]]:
    """Answers given on the comparison page, mapped back through the replies' ids."""
    pairs = {f"{p['domain']}/{p['prompt']}": p for p in compare_pairs(config_path)}
    rows, problems = [], []
    for path in answer_files:
        for row in answer_rows(path):
            name, choice = row.get("pair", ""), row.get("choice", "")
            shown = {"A": row.get("a", ""), "B": row.get("b", "")}
            pair = pairs.get(name)
            if pair is None:
                problems.append(f"{path.name}: unknown pair {name!r}")
                continue
            arms = {reply: arm for arm, reply in pair["ids"].items()}
            if set(shown.values()) != set(arms):
                problems.append(f"{path.name}: {name} shows replies {shown['A']!r} and {shown['B']!r}, "
                                "which are not this pair's replies; the page has changed since")
            elif choice not in CHOICES:
                if choice:
                    problems.append(f"{path.name}: {name} has choice {choice!r}")
            else:
                arm = "no preference" if choice == "none" else arms[shown[choice]]
                rows.append((pair["domain"], pair["prompt"], name, row.get("rater", ""),
                             arm, " ".join(row.get("reason", "").split()), choice))
    return rows, problems


def tally(key_path: Path, answer_files: list[Path]) -> int:
    data = json.loads(key_path.read_text(encoding="utf-8"))
    reader = page_rows if "areas" in data else key_rows
    rows, problems = reader(key_path, answer_files)
    if not rows:
        print("no answers found")
        for problem in problems:
            print(f"skipped: {problem}")
        return 1
    print("| Area | Prompt | Pair | Rater | Preferred | Reason |\n|---|---|---|---|---|---|")
    for r in sorted(rows):
        print("| " + " | ".join(cell.replace("|", "/") for cell in r[:6]) + " |")
    by_area: dict[str, Counter] = defaultdict(Counter)
    for domain, _, _, _, arm, _, _ in rows:
        by_area[domain][arm] += 1
        by_area["all"][arm] += 1
    print("\n| Area | With the skill | Without | No preference | Answers |\n|---|---|---|---|---|")
    for area in sorted(by_area, key=lambda a: (a == "all", a)):
        c = by_area[area]
        print(f"| {area} | {c['skill']} | {c['baseline']} | {c['no preference']} | {sum(c.values())} |")
    raters = len({r[3] for r in rows})
    sides = Counter(r[6] for r in rows)
    def times(n: int) -> str:
        return "once" if n == 1 else f"{n} times"
    print(f"\n{len(rows)} answer{'s' if len(rows) != 1 else ''} from {raters} rater{'s' if raters != 1 else ''}. "
          f"The reply shown as A was chosen {times(sides['A'])}, the one shown as B {times(sides['B'])}.")
    for problem in problems:
        print(f"skipped: {problem}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="an eval results folder, or with --tally the answer CSV files")
    parser.add_argument("--out", type=Path, default=Path("blind"), help="folder for sheet.html and key.json")
    parser.add_argument("--domain", action="append", default=[], help="only this area; repeatable")
    parser.add_argument("--run", default="1", help="which runs to pair, such as 1 or 1,2,3 (default 1)")
    parser.add_argument("--seed", type=int, help="fix the random order; recorded in the key")
    parser.add_argument("--with-code-charts", action="store_true", help="include chart scripts as text")
    parser.add_argument("--tally", type=Path, metavar="KEY", help="count answers against a sheet's key.json, or evals/compare.json for the site's page")
    args = parser.parse_args(argv)
    if args.tally:
        return tally(args.tally, [Path(p) for p in args.paths])
    if len(args.paths) != 1:
        parser.error("give one results folder")
    runs = {int(r) for r in args.run.split(",") if r.strip()}
    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(10**9)
    return build(Path(args.paths[0]), args.out, set(args.domain), runs, seed, args.with_code_charts)


if __name__ == "__main__":
    sys.exit(main())
