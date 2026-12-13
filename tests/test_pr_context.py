# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review verified in-memory Git snapshots without checking out the proposed branch."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from scorer import pr_context as context
from scorer.business import MANIFEST
from scorer.verify_calls import PythonCalls

BASE = "b" * 40
HEAD = "a" * 40
PATH = "src/store/pricing.py"
OLD = b"def total(price, discount):\n    return price - discount\n"
BAD = OLD.replace(b"-", b"+")
CALLER = b"from .pricing import total\n\ndef charge(x):\n    return total(x, 100)\n"
TEST = b"from store.checkout import charge\n\ndef test_total():\n    assert charge(1000) == 900\n"
CASE = {"file": PATH, "function": "total", "args": [1000, 100], "expected": 900}
POLICY = json.dumps({"version": 1, "cases": [CASE]}).encode()


def policy(*items):
    return json.dumps({"version": 1, "cases": items}).encode()


class Repository:
    def __init__(self, base, head):
        self.blobs = {}
        self.trees = {}
        self.read = []
        for sha, files in ((BASE, base), (HEAD, head)):
            entries = []
            for name, data in files.items():
                oid = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
                self.blobs[oid] = data
                entries.append({"path": name, "sha": oid, "type": "blob", "mode": "100644", "size": len(data)})
            self.trees[f"git/trees/{sha}?recursive=1"] = {"tree": entries, "truncated": False}

    def get(self, route):
        if route not in self.trees:
            raise OSError("Private failure message")
        return self.trees[route]

    def many(self, ids):
        self.read.extend(self.blobs[oid] for oid in ids)
        return {oid: self.blobs[oid] for oid in ids}


def run(base, head, *changed, repo=None):
    repository = repo or Repository(base, head)
    files = []
    calls = PythonCalls()
    for name in changed:
        files.append({"file": name, "status": "passed" if name in head else "removed", "findings": []})
        if name in head:
            calls.add(name, head[name])
            calls.changes[name] = calls.lines(name)
    result = context.run(repository.get, repository.many, HEAD, BASE, None, files, calls)
    return result, files


class PullRequestContext(unittest.TestCase):
    def test_skip_irrelevant_changes_and_stop_before_expired_tree_reads(self):
        get = Mock()
        result = context.run(get, None, HEAD, BASE, None, [{"file": "readme.md"}], None)
        self.assertNotIn("error", result)
        result = context.run(get, None, HEAD, BASE, 0, [{"file": "x.py"}], None)
        self.assertIn("error", result)
        get.assert_not_called()

    def test_unavailable_or_partial_tree_has_a_sanitized_error(self):
        for bad in (TimeoutError("Private failure message"), {"tree": [], "truncated": True}):
            get = Mock(side_effect=[{"tree": [], "truncated": False}, bad])
            result = context.run(get, None, HEAD, BASE, None, [{"file": "x.js"}], None)
            self.assertIn("trees", result["error"])
            self.assertNotIn("Private", str(result))

    def test_verified_unchanged_test_follows_an_indirect_call(self):
        base = {PATH: OLD, "src/store/checkout.py": CALLER, "tests/test_store.py": TEST}
        for data, expected in ((BAD, ["LOGIC002"]), (OLD + b"\n", [])):
            head = {**base, PATH: data}
            result, (report,) = run(base, head, PATH)
            self.assertEqual((result["read"], result["eligible"], result["assertions"]), (2, 2, 1))
            self.assertFalse(result["limited"])
            self.assertEqual([i["rule"] for i in report["findings"]], expected)
        # A proposed test cannot serve as unchanged evidence.
        result, (report,) = run(base, {**base, PATH: BAD, "tests/test_store.py": TEST + b"\n"}, PATH)
        self.assertEqual((result["read"], result["assertions"], report["findings"]), (1, 0, []))

    def test_signature_break_has_both_locations_and_no_extra_changed_files(self):
        path = "src/store/checkout.py"
        base = {PATH: OLD, path: CALLER}
        head = {**base, PATH: OLD.replace(b", discount", b", *, discount")}
        result, (report,) = run(base, head, PATH)
        self.assertEqual(result["calls"], 1)
        issue, = report["findings"]
        self.assertEqual((issue["rule"], issue["line"], issue["caller"]["file"]), ("PY-CALL001", 1, path))
        self.assertEqual(issue["caller"]["line"], 4)

    @patch.object(context, "MAX_NEIGHBORS", 1)
    def test_direct_import_wins_before_tests_and_same_directory(self):
        path = "run.py"
        base = {"a.py": b"pass", "test_run.py": TEST, PATH: OLD}
        head = {**base, path: b"from store.pricing import total\ntotal(5)\n"}
        repo = Repository(base, head)
        result, (report,) = run(base, head, path, repo=repo)
        self.assertEqual(repo.read, [OLD])
        self.assertEqual((result["eligible"], result["read"], result["limited"]), (3, 1, True))
        self.assertEqual(report["findings"][0]["definition"]["file"], PATH)

    @patch.object(context, "MAX_NEIGHBORS", 1)
    def test_matching_test_has_priority_but_missing_alias_never_resolves(self):
        for rival in ("store/pricing.py", "src/store/pricing/__init__.py"):
            base = {PATH: OLD, rival: OLD, "src/store/a.py": CALLER,
                    "test_pricing.py": b"from store.pricing import total\ntotal(200, 15)"}
            head = {**base, PATH: OLD.replace(b", discount", b", *, discount")}
            repo = Repository(base, head)
            result, (report,) = run(base, head, PATH, repo=repo)
            self.assertEqual(repo.read[-1], base["test_pricing.py"])
            self.assertTrue(result["limited"])
            self.assertEqual((result["calls"], report["findings"]), (0, []))

    def test_selection_accounts_for_both_sides_and_skips_oversize_neighbors(self):
        base = {PATH: OLD, "huge.py": b" " * (128 * 1024 + 1), "small.py": b"pass"}
        head = {**base, PATH: BAD + b"\n"}
        repo = Repository(base, head)
        with patch.object(context, "PRIOR_BYTES", len(OLD)):
            result, _ = run(base, head, PATH, repo=repo)
        self.assertEqual(repo.read, [b"pass"])
        self.assertEqual((result["read"], result["eligible"], result["limited"]), (1, 2, True))
        repo = Repository(base, head)
        repo.many = Mock(return_value={})
        result, _ = run(base, head, PATH, repo=repo)
        self.assertEqual((result["read"], result["limited"]), (0, True))

    def test_malformed_source_does_not_trigger_extra_python_reads(self):
        result, _ = run({}, {"bad.py": b"def broken("}, "bad.py")
        self.assertEqual((result["read"], result["eligible"]), (0, 0))

    def test_new_examples_check_unchanged_targets_and_link_expression(self):
        for path, data in (("cost.ts", b"export const total = (a: number, b: number) => a + b;"),
                           ("cost.js", b"export const total = (a, b) => a + b;"), (PATH, BAD)):
            result, (report,) = run({path: data}, {path: data, MANIFEST: policy(dict(CASE, file=path))}, MANIFEST)
            self.assertNotIn("error", result)
            self.assertEqual((result["examples"], report["status"]), (1, "findings"))
            issue, = report["findings"]
            self.assertEqual((issue["rule"], issue["definition"]["file"]), ("LOGIC001", path))
            self.assertIn("Proposed example 1", issue["problem"])
            for private in ("1000", "900", "1100", "total"):
                self.assertNotIn(private, str(issue))

    def test_review_checks_the_same_invoice_and_suspension_rules_as_local_replay(self):
        examples = Path(__file__).resolve().parents[1] / "examples"
        for sample, line in (("maintenance/invoice.json", 5), ("pr-review/suspended-export.json", 2)):
            pair = json.loads((examples / sample).read_text(encoding="utf-8"))
            path = pair["example"]["file"]
            original = {MANIFEST: policy(pair["example"]), path: pair["original"].encode()}
            corrected = {**original, path: pair["corrected"].encode()}
            with self.subTest(sample=sample):
                result, (report,) = run(corrected, original, path)
                self.assertEqual(result["base_examples"], [{"case": 1, "result": "mismatch"}])
                finding, = report["findings"]
                self.assertEqual((finding["rule"], finding["line"]), ("LOGIC001", line))
                result, (report,) = run(original, corrected, path)
                self.assertEqual(result["base_examples"], [{"case": 1, "result": "match"}])
                self.assertEqual((report["status"], report["findings"]), ("passed", []))

    def test_untouched_invoice_uses_the_changed_provider_without_executing_code(self):
        client = "src/store/invoice.py"
        source = (b"from .pricing import total as due\n"
                  b"def invoice(amount):\n"
                  b"    return amount + due(amount, threshold=5000)\n")
        prices = b"def total(amount, *, threshold):\n    return 0 if amount >= threshold else 399\n"
        cases = [dict(file=client, function="invoice", args=[n], expected=answer)
                 for n, answer in ((4999, 5398), (5000, 5000), (5001, 5001))]
        base = {MANIFEST: policy(*cases), client: source, PATH: prices}
        head = {**base, PATH: prices.replace(b">=", b">")}
        with patch("subprocess.Popen", side_effect=AssertionError), patch("socket.socket", side_effect=AssertionError):
            result, (report,) = run(base, head, PATH)
        self.assertEqual(result["examples"], 3)
        self.assertEqual([item["result"] for item in result["base_examples"]], ["match", "mismatch", "match"])
        finding, = report["findings"]
        self.assertEqual((finding["rule"], finding["line"], finding["column"], finding["case"]),
                         ("LOGIC001", 2, 12, 2))
        self.assertEqual(finding["caller"], {"file": client, "line": 3, "column": 21})
        for private in ("5000", "threshold", "5398", "due", "399"):
            self.assertNotIn(private, str((result, report)))
        corrected, (report,) = run(head, base, PATH)
        self.assertEqual((corrected["examples"], report["status"]), (3, "passed"))
        # Replacing the contract in this PR cannot hide the previous policy.
        replacement = policy(dict(cases[1], expected=5399))
        result, (report, _) = run(base, {**head, MANIFEST: replacement}, PATH, MANIFEST)
        self.assertEqual((result["examples"], result["removed_examples"]), (4, 2))
        self.assertEqual(report["findings"][0]["case"], 2)

    def test_imported_provider_is_reached_through_local_invoice_helpers(self):
        client, supplier = "invoice.py", "shipping.py"
        source = (b"from shipping import free\n"
                  b"def fee(n): return 0 if free(n) else 399\n"
                  b"def invoice(n): return n + fee(n)\n")
        prices = b"def free(n): return n >= 5000\n"
        contract = policy({"file": client, "function": "invoice", "args": [5000], "expected": 5000})
        base = {MANIFEST: contract, client: source, supplier: prices}
        changed = prices.replace(b">=", b">")
        for caller in [source, source.replace(b"n + fee(n)", b"n + due(n)") + b"def due(n): return fee(n)\n"]:
            original = {**base, client: caller}
            proposal = {**original, supplier: changed}
            result, (report,) = run(original, proposal, supplier)
            self.assertEqual(result["base_examples"], [{"case": 1, "result": "mismatch"}])
            issue, = report["findings"]
            self.assertEqual((issue["rule"], issue["line"]), ("LOGIC001", 1))
            self.assertEqual(issue["caller"], {"file": client, "line": 2, "column": 25})
            fixed, (report,) = run(proposal, original, supplier)
            self.assertEqual(fixed["base_examples"], [{"case": 1, "result": "match"}])
            self.assertEqual(report["status"], "passed")
        # A helper which never receives a call from the contract is irrelevant.
        untouched = {**base, client: source.replace(b"n + fee(n)", b"n")}
        result, _ = run(untouched, {**untouched, supplier: changed}, supplier)
        self.assertNotIn("base_examples", result)
        for dubious in [source.replace(b"else 399", b"else invoice(n)"),
                        source.replace(b"free(n)", b"free(n, n)"),
                        source + b"def fee(n): return 0\n",
                        source.replace(b"import free", b"import free as list").replace(b"free(n)", b"list(n)")]:
            original = {**base, client: dubious}
            result, (report,) = run(original, {**original, supplier: changed}, supplier)
            self.assertEqual(result["base_examples"], [{"case": 1, "result": "unknown"}])
            self.assertEqual((report["status"], report["findings"]), ("incomplete", []))

    def test_direct_invoice_and_manifest_changes_can_use_unchanged_provider(self):
        client = "checkout.py"
        caller = b"from store.pricing import total\ndef bill(n): return total(n, 100)\n"
        contract = policy(dict(file=client, function="bill", args=[1000], expected=900))
        base = {client: caller, PATH: BAD}
        result, (report,) = run(base, {**base, MANIFEST: contract}, MANIFEST)
        self.assertEqual(result["examples"], 1)
        self.assertEqual(report["findings"][0]["definition"]["file"], client)
        base = {**base, MANIFEST: contract, PATH: OLD}
        result, (report,) = run(base, {**base, client: caller.replace(b"100", b"120")}, client)
        self.assertEqual((result["examples"], report["findings"][0]["line"]), (1, 2))
        self.assertNotIn("caller", report["findings"][0])
        mixed = (b"from store.pricing import total\ndef bill(n): return total(n, 1) + helper(n)\n"
                 b"def helper(n): return n")
        result, (report,) = run(base, {**base, client: mixed}, client)
        self.assertEqual((result["examples"], report["findings"][0]["rule"]), (1, "LOGIC001"))
        for invalid in [b"from .pricing import total\ndef bill(n): return total(n, 1)",
                        b"from store.pricing import total\ndef bill(n): return",
                        mixed + b"()",
                        b"from store.pricing import total\ndef bill("]:
            result, (report,) = run(base, {**base, client: invalid}, client)
            self.assertEqual((result["examples"], report["status"]), (0, "incomplete"))

    def test_imported_contracts_do_not_guess_a_provider_or_blame_existing_failures(self):
        client = "checkout.py"
        caller = b"from store.pricing import total\ndef bill(n): return total(n, 100)\n"
        contract = policy(dict(file=client, function="bill", args=[1000], expected=900))
        base = {client: caller, MANIFEST: contract, PATH: OLD}
        for extra in [{"store/pricing.py": OLD}, {"src/store/pricing/__init__.py": b" " * 131073},
                      {PATH: BAD}, {client: caller + b"def f(total): return total"},
                      {client: caller + b"def other(): return 1\nsetup()"},
                      {client: caller.replace(b"total(n, 100)", b"total(n, 50) + total(n, 50) - n")},
                      {client: caller.replace(b"total(n, 100)", b"total(n, 100) + other(n)") +
                       b"from fees import other\n"}]:
            before = {**base, **extra}
            result, (report,) = run(before, {**before, PATH: BAD + b"\n"}, PATH)
            self.assertEqual(result["base_examples"], [{"case": 1, "result": "unknown"}])
            self.assertEqual((report["status"], report["findings"]), ("incomplete", []))
        for bad in (b"def total(", b"\0", b"@wrapper\ndef total(a,b): return 100",
                    b"def total(a,b): return 100\nsetup()", b"def total(a,b): return 1 / 0",
                    b"def total(a,b): return run(a)", b"x" * 131073):
            result, (report,) = run(base, {**base, PATH: bad}, PATH)
            self.assertEqual((result["examples"], report["status"]), (0, "incomplete"))
        result, (report,) = run(base, {client: caller, MANIFEST: contract}, PATH)
        self.assertIn("removed", result["error"])
        self.assertEqual((report["status"], result["base_examples"][0]["result"]), ("removed", "unknown"))
        # A newly added provider has no baseline. A caller changed on another
        # page cannot be used to attribute the mismatch to this page either.
        for before in [{client: caller, MANIFEST: contract}, {**base, client: caller + b"\n"}]:
            result, (report,) = run(before, {**base, PATH: BAD}, PATH)
            self.assertEqual((result["examples"], report["status"]), (0, "incomplete"))
        for limit in ("MAX_FILES", "MAX_BYTES", "MAX_PARSE"):
            with patch.object(context.business_imports, limit, 0):
                result, (report,) = run(base, {**base, PATH: BAD}, PATH)
            self.assertEqual((result["examples"], report["status"]), (0, "incomplete"))
        result, _ = run(base, {**base, "other.py": b"pass"}, "other.py")
        self.assertNotIn("base_examples", result)
        self.assertEqual(result["examples"], 0)

    def test_changing_expectation_cannot_hide_a_base_failure(self):
        base = {MANIFEST: POLICY, PATH: OLD}
        head = {MANIFEST: policy(dict(CASE, expected=1100)), PATH: BAD}
        result, (report, manifest) = run(base, head, PATH, MANIFEST)
        self.assertEqual((result["examples"], result["removed_examples"]), (2, 0))
        self.assertEqual(manifest["findings"], [])
        issue, = report["findings"]
        self.assertEqual(issue["line"], 2)
        self.assertIn("Base example 1", issue["problem"])
        self.assertNotIn("definition", issue)

    def test_retained_examples_run_once_and_removed_examples_still_apply(self):
        base = {MANIFEST: policy(CASE, dict(CASE, args=[0, 0], expected=0)), PATH: OLD}
        head = {MANIFEST: POLICY, PATH: BAD}
        result, (report, _) = run(base, head, PATH, MANIFEST)
        self.assertEqual((result["examples"], result["removed_examples"]), (2, 1))
        self.assertNotIn("error", result)
        self.assertEqual(len(report["findings"]), 1)

    def test_base_policy_survives_invalid_or_deleted_head_policy(self):
        base = {MANIFEST: POLICY, PATH: OLD}
        for change in ({}, {MANIFEST: b'{"version": "Private error"}'}, {MANIFEST: b"\0"}):
            result, (report, _) = run(base, {PATH: BAD, **change}, PATH, MANIFEST)
            self.assertIn("error", result)
            self.assertNotIn("Private", str(result))
            self.assertEqual(report["findings"][0]["rule"], "LOGIC001")
            self.assertEqual(result["examples"], 1)

    def test_invalid_base_and_missing_targets_do_not_look_clean(self):
        for base, head, change in (
                ({MANIFEST: b"{}"}, {PATH: OLD, MANIFEST: b"{}"}, PATH),
                ({}, {MANIFEST: POLICY}, MANIFEST),
                ({MANIFEST: POLICY, PATH: OLD}, {MANIFEST: POLICY}, PATH),
                ({MANIFEST: POLICY, PATH: OLD}, {MANIFEST: POLICY, PATH: b"\0"}, PATH)):
            result, _ = run(base, head, change)
            self.assertIn("error", result)
            self.assertEqual(result["examples"], 0)

    def test_unrelated_examples_do_not_expand_the_read_set(self):
        base = {MANIFEST: POLICY, PATH: BAD}
        head = {**base, "a.js": b"export const a = 0;"}
        repo = Repository(base, head)
        result, _ = run(base, head, "a.js", repo=repo)
        self.assertEqual((repo.read, result["examples"]), ([POLICY], 0))
        self.assertNotIn("error", result)

    def test_batch_reads_reach_a_caller_beyond_the_first_hundred_files(self):
        filler = {f"src/store/a{i}.py": f"x = {i}".encode() for i in range(160)}
        last = "src/store/z_checkout.py"
        base = {PATH: OLD, last: CALLER, **filler}
        head = {**base, PATH: OLD.replace(b", discount", b", *, discount")}
        repo = Repository(base, head)
        repo.many = Mock(wraps=repo.many)
        result, (report,) = run(base, head, PATH, repo=repo)
        self.assertEqual((result["read"], result["eligible"], result["limited"]), (161, 161, False))
        self.assertEqual(report["findings"][0]["caller"]["file"], last)
        self.assertEqual(report["findings"][0]["rule"], "PY-CALL001")
        self.assertLessEqual(max(len(c.args[0]) for c in repo.many.call_args_list), 20)

    def test_batch_failure_does_not_spend_the_whole_api_budget(self):
        base = {f"a{i}.py": f"x = {i}".encode() for i in range(125)}
        head = {**base, PATH: OLD}
        repo = Repository(base, head)
        repo.get = Mock(wraps=repo.get)
        repo.many = Mock(side_effect=OSError)
        result, _ = run(base, head, PATH, repo=repo)
        self.assertEqual((result["read"], result["limited"]), (0, True))
        self.assertEqual(repo.get.call_count, 2 + context.MAX_FALLBACKS)

    def test_unchanged_module_can_make_two_changed_paths_ambiguous(self):
        caller = b"from pricing import price\norder = price(9)"
        target = b"def price(a, b): return a + b"
        for rival in ("pricing.py", "src/pricing/__init__.py"):
            base = {rival: b"def price(a): return a"}
            head = {**base, "src/pricing.py": target, "order.py": caller}
            _, (_, report) = run(base, head, "src/pricing.py", "order.py")
            self.assertNotIn("calls_checked", report)
            self.assertEqual(report["findings"], [])
        _, (_, report) = run({}, {"src/pricing.py": target, "order.py": caller}, "src/pricing.py", "order.py")
        self.assertEqual(report["calls_checked"], 1)
        self.assertEqual(report["findings"][0]["rule"], "PY-CALL002")

    def test_failed_parses_are_separate_from_successful_reads(self):
        from scorer import pr_comment
        base = {PATH: b"def invalid(", "client.py": b"def invalid("}
        result, files = run(base, {**base, PATH: OLD}, PATH)
        self.assertEqual((result["read"], result["eligible"], result["unparsed"]), (1, 1, [PATH, "client.py"]))
        self.assertTrue(result["limited"])
        text = list(pr_comment._context_rows({"context": result, "files": files}))
        self.assertIn("could not parse 2 file versions", "\n".join(text))

    def test_fenced_chart_is_data_and_a_real_caller_still_fails(self):
        from scorer import pr_comment
        path = "evals/results/run/model/dataviz/chart.baseline.3.py"
        source = b"from store.pricing import total\ntotal(5, 1)\n"
        caller = path.replace("baseline", "skill")
        base = {PATH: OLD, path: b"```python\n" + source + b"```\n", caller: source}
        head = {**base, PATH: OLD.replace(b", discount", b", *, discount")}
        result, files = run(base, head, PATH)
        self.assertEqual((result["read"], result["eligible"], result["calls"]), (2, 2, 1))
        self.assertEqual(result["fenced_examples"], [path])
        self.assertFalse(result["limited"])
        issue, = files[0]["findings"]
        self.assertEqual((issue["rule"], issue["caller"]["file"]), ("PY-CALL001", caller))
        rows = list(pr_comment._context_rows({"context": result, "files": files}))
        self.assertIn("1 fenced Python example", "\n".join(rows))

    def test_fence_handling_requires_one_valid_unchanged_archived_reply(self):
        path = "evals/results/run/dataviz/chart.skill.1.py"
        valid = b"```python\npass\n```"
        for name, data in (
                ("client.py", valid), ("evals/results/run/dataviz/check.py", valid),
                (path, b"text\n" + valid), (path, valid + b"\ntext"), (path, valid + b"\n" + valid),
                (path, b"```python\ndef bad(\n```"), (path, b"```python\n  \n```")):
            with self.subTest(name=name, data=data):
                base = {name: data}
                result, _ = run(base, {**base, PATH: OLD}, PATH)
                self.assertEqual(result["unparsed"], [name])
                self.assertTrue(result["limited"])
                self.assertNotIn("fenced_examples", result)
        base = {path: valid, "other.py": b"pass"}
        result, _ = run(base, {**base, path: OLD}, path)
        self.assertEqual(result["unparsed"], [path])
        self.assertTrue(result["limited"])

    def test_expose_only_explicit_base_outcomes(self):
        from scorer import pr_comment
        second = dict(CASE, args=[0, 0], expected=0)
        third = dict(CASE, file="missing.py")
        base = {MANIFEST: policy(CASE, third, second), PATH: OLD, "missing.py": OLD}
        head = {MANIFEST: policy(second, dict(CASE, expected=1100)), PATH: BAD}
        result, files = run(base, head, PATH, MANIFEST, "missing.py")
        self.assertIn("error", result)
        self.assertEqual(result["base_examples"], [
            dict(case=1, result="mismatch"), dict(case=2, result="unknown"), dict(case=3, result="match")])
        result["assertions"] = 1
        text = " ".join(pr_comment._context_rows(dict(context=result, files=files)))
        self.assertIn("mismatch 1 · unknown 2 · match 3", text)
        self.assertIn("1 assertion compared before and after", text)
        self.assertNotIn("1100", text)
        self.assertNotIn("total", text)
