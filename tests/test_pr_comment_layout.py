# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the import diagram and the collapsed sections without running a linter or Mermaid."""
from copy import deepcopy
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from scorer import pr_bot, pr_comment

SHA = "c" * 40
REPO = "shop/demo"
LABEL = r"[A-Za-z0-9_./-]{1,40}"
# Every line a diagram may contain. Anything else means a file name reached the syntax.
GRAMMAR = re.compile("|".join((
    r"flowchart LR",
    r"  accTitle: Import graph",
    r"  accDescr: Changed modules come first\. Each arrow points from a file to one that imports it\.",
    rf'  n\d+(?:\["{LABEL}"\]|\("{LABEL}"\)|\(\["{LABEL}"\]\))',
    r"  n\d+ --> n\d+",
    r"  classDef (?:changed|importer|test) [a-z0-9:#,. -]+",
    r"  class n\d+(?:,n\d+)* (?:changed|importer|test)",
)))
NODE = re.compile(rf'  (n\d+)(\["|\("|\(\[")({LABEL})(?:"\]|"\)|"\]\))')
SHAPES = {'["': "changed", '("': "importer", '(["': "test"}
HOSTILE = [
    'a"] --> evil["x', "b`]`", "c\nclick n0 call alert(1)", "%%{init: {'securityLevel':'loose'}}%%",
    'click n0 href "https://evil.invalid"', "x --> y", "semi;colon;n0-->n1", "end", "style n0 fill:red",
    "<img src=x onerror=alert(1)>", "[link](javascript:alert(1))", "@team", "```\n# heading", "\u2028line",
    "\uff43\uff4c\uff49\uff43\uff4b.ts", "p\u0430ypal.ts", "\u202eevil.ts", "a" * 500 + ".ts", "deep/" * 60 + "leaf.ts",
    "tests/\x00null.py", "x#quot;y", "&lt;b&gt;", "classDef changed fill:red", "n0", "-->",
    "subgraph A", ":::changed", '\\"escaped', "accTitle: owned", "{{hexagon}}", "((circle))", "|label|",
]


def route(*names, line=3):
    return [dict(file=names[0])] + [dict(file=name, line=line) for name in names[1:]]


def graph(*traces, omitted=0, roots=None):
    roots = roots or sorted({trace[0]["file"] for trace in traces})
    return dict(roots=roots, scanned=len(traces), eligible=len(traces), limited=False, unresolved=0,
                traces=list(traces), omitted=omitted)


def finding(scope, line, **extra):
    return dict(line=line, column=2, rule="F821", scope=scope, problem="Unknown name.", fix="Import it.", **extra)


def review(impact=None, findings=(), name="fees.ts", **extra):
    item = dict(file=name, tool="oxlint", findings=list(findings), status="findings" if findings else "passed")
    data = dict(sha=SHA, files=[item], removed=0, unscanned=0, **extra)
    if impact is not None:
        data["impact"] = impact
    return data


def summary(data):
    with patch.dict(os.environ, GITHUB_REPOSITORY=REPO):
        return "\n".join(pr_bot._summary_rows(data))


def diagrams(text):
    return re.findall(r"```mermaid\n(.*?)\n```", text, re.DOTALL)


def nodes(block):
    return {node: (label, SHAPES[shape]) for node, shape, label in NODE.findall(block)}


def classes(block):
    found = {}
    for kind, members in re.findall(r"  class (\S+) (\S+)", block):
        for node in kind.split(","):
            found[node] = members
    return found


def layout(body):
    """Pair each line with the summaries of the <details> blocks around it."""
    stack, placed, last = [], [], None
    for line in body.split("\n"):
        if line == "<details>":
            stack.append(None)
        elif line.startswith("<summary>") and stack and stack[-1] is None:
            stack[-1] = line[len("<summary>"):-len("</summary>")]
        elif line == "</details>":
            stack.pop()
        placed.append((line, tuple(stack)))
        last = line
    if stack or last is None:
        raise AssertionError("Unbalanced <details>")
    return placed


def where(body, text):
    return [scopes for line, scopes in layout(body) if text in line]


class ImportDiagram(unittest.TestCase):
    def test_diagram_appears_only_when_the_report_has_import_paths(self):
        for data in (review(), review(graph())):
            for text in (pr_comment.render(data, 3, REPO), summary(data)):
                self.assertEqual(diagrams(text), [])
                self.assertNotIn("Import paths as text", text)
                self.assertNotIn("#### Import impact", text)
        data = review(graph(route("fees.ts", "cart.ts"), route("fees.ts", "store.ts"), omitted=4))
        body = pr_comment.render(data, 3, REPO)
        self.assertEqual(len(diagrams(body)), 1)
        self.assertEqual(len(diagrams(summary(data))), 1)
        self.assertEqual(where(body, "```mermaid"), [("Import impact · 1 changed module · 6 potential dependents",)])
        self.assertEqual(where(body, "cart.ts#L3"), [("Import impact · 1 changed module · 6 potential dependents",
                                                      "Import paths as text · 2 paths")])

    def test_classes_and_shapes_separate_changed_modules_importers_and_test_candidates(self):
        traces = [route("fees.ts", "cart.ts", "cart.spec.ts"), route("fees.ts", "store.ts"),
                  route("tax.py", "tests/test_tax.py"), route("fees.ts", "cart.ts")]
        data = review(graph(*traces))
        original = deepcopy(data)
        for text in (pr_comment.render(data, 3, REPO), summary(data)):
            block = diagrams(text)[0]
            found = nodes(block)
            kinds = {label: kind for label, kind in found.values()}
            self.assertEqual(kinds, {"fees.ts": "changed", "tax.py": "changed", "cart.ts": "importer",
                                     "store.ts": "importer", "cart.spec.ts": "test", "tests/test_tax.py": "test"})
            # The shape and the class agree, and each file is one node even when two paths share it.
            self.assertEqual(classes(block), {node: kind for node, (_, kind) in found.items()})
            self.assertEqual(sorted(found), [f"n{i}" for i in range(6)])
            ids = {label: node for node, (label, _) in found.items()}
            edges = re.findall(r"  (n\d+) --> (n\d+)", block)
            self.assertEqual(sorted(edges), sorted([(ids["fees.ts"], ids["cart.ts"]),
                                                    (ids["cart.ts"], ids["cart.spec.ts"]),
                                                    (ids["fees.ts"], ids["store.ts"]),
                                                    (ids["tax.py"], ids["tests/test_tax.py"])]))
            for kind in ("changed", "importer", "test"):
                self.assertEqual(block.count(f"classDef {kind} "), 1)
            self.assertNotIn("diagram shows", text)
        self.assertEqual(data, original)
        plain = diagrams(pr_comment.render(review(graph(route("fees.ts", "cart.ts"))), 3, REPO))[0]
        self.assertNotIn("classDef test", plain)
        self.assertIn("class n1 importer", plain)

    def test_caps_draw_whole_paths_and_count_the_paths_left_out(self):
        wide = review(graph(*[route("fees.ts", f"view{i}.ts") for i in range(40)]))
        block = diagrams(pr_comment.render(wide, 3, REPO))[0]
        self.assertEqual(len(nodes(block)), 15)
        self.assertEqual(block.count(" --> "), 14)
        self.assertIn("The diagram shows 14 of 40 import paths.", pr_comment.render(wide, 3, REPO))
        full = summary(wide)
        self.assertEqual(len(nodes(diagrams(full)[0])), 41)
        self.assertNotIn("diagram shows", full)
        # Twenty-five paths over ten files reach the edge cap first.
        dense = review(graph(*[route(f"root{a}.ts", f"use{b}.ts") for a in range(5) for b in range(5)]))
        body = pr_comment.render(dense, 3, REPO)
        self.assertEqual(diagrams(body)[0].count(" --> "), 20)
        # Four roots and five importers carry the first 20 paths.
        self.assertEqual(len(nodes(diagrams(body)[0])), 9)
        self.assertIn("The diagram shows 20 of 25 import paths.", body)
        self.assertEqual(diagrams(summary(dense))[0].count(" --> "), 25)
        # The summary has a larger cap of its own.
        many = review(graph(*[route("fees.ts", f"page{i}.ts") for i in range(100)]))
        full = summary(many)
        self.assertEqual(len(nodes(diagrams(full)[0])), 60)
        self.assertIn("The diagram shows 59 of 100 import paths.", full)
        self.assertEqual(full.count("#L3"), 100)

    def test_a_path_longer_than_the_cap_leaves_only_the_list(self):
        # The analyzer stops at four hops. A longer path from another source still has to fit.
        for size, text in ((17, lambda data: pr_comment.render(data, 3, REPO)), (61, summary)):
            body = text(review(graph(route(*[f"step{i}.ts" for i in range(size)]))))
            self.assertEqual(diagrams(body), [])
            self.assertIn("The import paths are too long to draw. Read them in the list below.", body)
            self.assertIn(f"step{size - 1}.ts#L3", body)
        self.assertEqual(len(diagrams(summary(review(graph(route(*[f"s{i}.ts" for i in range(17)])))))), 1)

    def test_hostile_file_names_stay_inert_labels(self):
        traces = [route(HOSTILE[0], name) for name in HOSTILE[1:]]
        traces.append(route(HOSTILE[0], HOSTILE[5], "tests/" + HOSTILE[2]))
        data = review(graph(*traces, roots=HOSTILE[:1]))
        blocks = []
        for text in (pr_comment.render(data, 3, REPO), summary(data)):
            block = diagrams(text)[0]
            blocks.append(block)
            lines = block.split("\n")
            self.assertTrue(block.isascii())
            for line in lines:
                self.assertRegex(line, f"^(?:{GRAMMAR.pattern})$")
            found = nodes(block)
            self.assertEqual(len(found), sum(line.startswith("  n") and " --> " not in line for line in lines))
            for raw in ("%%", "click n", "-->evil", "://", "<", "`", ";", ":::", "\u202e", "\u2028", "javascript:"):
                self.assertNotIn(raw, block)
            self.assertEqual(text.count("```") % 2, 0)
            self.assertEqual(text.count("<details>"), text.count("</details>"))
        # The comment draws the first 14 paths. The summary draws all of them.
        self.assertEqual((len(nodes(blocks[0])), len(nodes(blocks[1]))), (15, len(HOSTILE) + 1))
        labels = [label for label, _ in nodes(blocks[1]).values()]
        for expected in ("_____.ts", "p_ypal.ts", "_evil.ts", "_line", ".../deep/leaf.ts", "a" * 20 + "..." + "a" * 14 + ".ts",
                         "x_quot_y", "_lt_b_gt_", "c_click_n0_call_alert_1_", "___init____securityLevel___loose_____"):
            self.assertIn(expected, labels)
        body = pr_comment.render(data, 3, REPO)
        self.assertEqual(body.count("<!--"), 1)
        self.assertNotIn("@team", body)

    def test_long_paths_keep_the_parent_folder_and_file_name(self):
        label = pr_comment._node_label
        self.assertEqual(label("src/checkout/cart.ts"), "src/checkout/cart.ts")
        self.assertEqual(label("packages/storefront/src/features/checkout/view/cart.ts"), ".../view/cart.ts")
        self.assertEqual(label("x" * 60 + "/y.ts"), "x" * 20 + "..." + "x" * 12 + "/y.ts")
        self.assertEqual(label("a/" + "b" * 80 + ".test.ts"), "a/" + "b" * 18 + "..." + "b" * 9 + ".test.ts")
        self.assertEqual(label("deep/dir/parent/" + "c" * 80 + ".py"), ".../parent/" + "c" * 9 + "..." + "c" * 14 + ".py")
        self.assertEqual(label(""), "_")
        self.assertEqual(label("caf\u00e9/\u00fc.py"), "caf_/_.py")
        for name in HOSTILE:
            with self.subTest(name=name[:20]):
                self.assertRegex(label(name), f"^{LABEL}$")


class CollapsedSections(unittest.TestCase):
    def report(self):
        issues = [finding("changed", 4), finding("context", 9), finding("unknown", 12),
                  finding("context", 20, preexisting=True), finding("context", 21, preexisting=True)]
        data = review(graph(route("fees.ts", "cart.ts", "cart.test.ts"), route("fees.ts", "store.ts")), issues)
        data["files"][0]["change"] = dict(summary="Changed a source file.", check="Test a normal input.", line=4)
        data["files"].append(dict(file="notes.md", tool="Text checks", status="passed", findings=[], level="text",
                                  change=dict(summary="Changed documentation.", check="Check the links.")))
        return data

    def test_blocking_items_stay_visible_and_the_rest_collapses(self):
        data = self.report()
        body = pr_comment.render(data, 3, REPO)
        older = "Found before this pull request · does not block · 2 findings"
        impact = "Import impact · 1 changed module · 2 potential dependents"
        for text in ("**Why this result**", "#### On changed lines", "fees.ts:4:2", "#### Elsewhere in the file",
                     "fees.ts:9:2", "#### Diff unavailable or incomplete", "fees.ts:12:2",
                     "**Manual review required before merging.**", "- **Basic text checks**",
                     "**Automated check blocked.**"):
            self.assertEqual(where(body, text), [()], text)
        self.assertEqual(where(body, "fees.ts:20:2"), [(older,)])
        self.assertEqual(where(body, "fees.ts:21:2"), [(older,)])
        self.assertEqual(where(body, "```mermaid"), [(impact,)])
        self.assertEqual(where(body, "cart.test.ts#L3"), [(impact, "Import paths as text · 2 paths")])
        self.assertEqual(where(body, "Test a normal input."), [("What changed · 2 files",)])
        self.assertEqual(where(body, "| `notes.md` |"), [("File coverage · 2 paths",)])
        labels = [line for line in body.split("\n") if line.startswith("<summary>")]
        self.assertEqual(labels, [f"<summary>{older}</summary>", f"<summary>{impact}</summary>",
                                  "<summary>Import paths as text · 2 paths</summary>",
                                  "<summary>What changed · 2 files</summary>", "<summary>File coverage · 2 paths</summary>"])
        order = ["**Why this result**", "#### On changed lines", "**Manual review required", "Import impact** ·",
                 older, impact, "What changed ·", "File coverage ·", "**Automated check blocked.**"]
        offsets = [body.index(text) for text in order]
        self.assertEqual(offsets, sorted(offsets))
        # GitHub renders Markdown inside <details> only after a blank line.
        rows = body.split("\n")
        for index, row in enumerate(rows):
            if row.startswith("<summary>"):
                self.assertEqual(rows[index + 1], "")
            if row in ("</details>", "```mermaid", "<details>"):
                self.assertEqual(rows[index - 1], "")
        self.assertTrue(pr_comment.needs_review(data))

    def test_blocking_findings_are_never_collapsed_even_past_the_limit(self):
        many = [finding("changed", n) for n in range(1, 15)] + [finding("context", 90, preexisting=True)]
        body = pr_comment.render(review(None, many), 3, REPO)
        for n in range(1, 13):
            self.assertEqual(where(body, f"fees.ts:{n}:2"), [()])
        self.assertEqual(where(body, "3 more findings omitted."), [()])
        self.assertNotIn("<summary>Found before", body)
        self.assertNotIn("fees.ts:90:2", body)
        mostly_old = [finding("changed", 1)] + [finding("context", n, preexisting=True) for n in range(30, 45)]
        body = pr_comment.render(review(None, mostly_old), 3, REPO)
        older = ("Found before this pull request · does not block · 15 findings",)
        self.assertEqual(where(body, "fees.ts:1:2"), [()])
        self.assertEqual(where(body, "fees.ts:40:2"), [older])
        self.assertEqual(where(body, "4 more findings omitted."), [older])
        self.assertNotIn("fees.ts:41:2", body)

    def test_repository_error_leads_the_blocking_items(self):
        data = review(None, [finding("changed", 4)], context=dict(error="Stopped early."))
        body = pr_comment.render(data, 3, REPO)
        self.assertEqual(body.count("**Repository checks incomplete.** Stopped early."), 1)
        self.assertLess(body.index("Repository checks incomplete"), body.index("#### On changed lines"))
        self.assertIn("**Repository checks incomplete.** Stopped early.", summary(data))


class Budgets(unittest.TestCase):
    def test_comment_budget_drops_the_diagram_before_paths_and_never_drops_findings(self):
        long = "/".join(["folder" * 6] * 3)
        traces = [route("fees.ts", f"{long}/a{i}.ts", f"{long}/b{i}.ts", f"{long}/c{i}.ts", f"tests/{i}.test.ts")
                  for i in range(40)]
        issues = [finding("changed", 4), finding("context", 8, preexisting=True)]
        data = review(graph(*traces), issues)
        data["files"][0]["change"] = dict(summary="Changed a source file.", check="Test a normal input.", line=4)
        seen = set()
        for budget in [*range(1800, 9000, 350), 55_000]:
            with self.subTest(budget=budget), patch.object(pr_comment, "COMMENT_BYTES", budget):
                body = pr_comment.render(data, 3, REPO)
                self.assertLessEqual(len(body.encode("utf-8")), budget)
                self.assertEqual(where(body, "fees.ts:4:2"), [()])
                self.assertIn("<summary>Found before this pull request", body)
                self.assertIn("File coverage · 1 path", body)
                self.assertTrue(body.endswith("`github-actions[bot]`"))
                self.assertEqual(body.count("```") % 2, 0)
                layout(body)
                paths = body.count(".test.ts#L3")
                drawn = len(diagrams(body))
                if drawn:
                    # Each path adds four new files, so three whole paths fit under the cap of 15.
                    self.assertEqual(len(nodes(diagrams(body)[0])), 13)
                    self.assertIn("The diagram shows 3 of 40 import paths.", body)
                    self.assertGreater(paths, 0)
                if paths and not drawn:
                    self.assertIn(pr_comment.DROPPED, body)
                else:
                    self.assertNotIn(pr_comment.DROPPED, body)
                seen.add((bool(paths), bool(drawn)))
        self.assertEqual(seen, {(False, False), (True, False), (True, True)})

    def test_summary_keeps_the_fenced_diagram_whole_at_the_step_limit(self):
        data = review(graph(*[route("fees.ts", f"page{i}.ts") for i in range(100)]))
        rows = list(pr_bot._summary_rows(data))
        block = next(index for index, row in enumerate(rows) if row.startswith("```mermaid"))
        before = sum(len((row + "\n").encode("utf-8")) for row in rows[:block])
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "summary.md"
            # Leave room for every row before the diagram, but not for the diagram itself.
            out.write_bytes(b"x" * (1024 * 1024 - 1 - before - 400))
            with patch.dict(os.environ, GITHUB_REPOSITORY=REPO, GITHUB_STEP_SUMMARY=str(out)):
                pr_bot.write_summary(data)
            text = out.read_text(encoding="utf-8")
        self.assertIn(pr_comment.LEGEND, text)
        self.assertNotIn("```", text)
        self.assertIn("Summary truncated.", text)
        self.assertLess(len(text.encode("utf-8")), 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
