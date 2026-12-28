# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review a pull request with a local model and publish only grounded findings."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scorer import pr_model

SHA = "a" * 40
PATCH = "@@ -1,3 +1,3 @@\n def last(items):\n-    return items[-1]\n+    return items[len(items)]\n"
FILES = [{"filename": "src/last.py", "status": "modified", "patch": PATCH},
         {"filename": "logo.png", "status": "modified"},
         {"filename": "old.py", "status": "removed", "patch": "@@ -1 +0,0 @@\n-x = 1\n"}]
FINDING = {"id": 1, "line": 2, "severity": "bug", "claim": "Reads past the end. Ask @octocat about #12.",
           "evidence": "return items[len(items)]", "test": "last([1]) returns 1."}


def getter(files=FILES, changed=3):
    def get(path):
        if path.endswith("/files?per_page=100"):
            return files
        return {"head": {"sha": SHA}, "changed_files": changed}
    return get


class Items(unittest.TestCase):
    def test_hunks_skip_removed_binary_and_secret_files(self):
        secret = {"filename": "conf.py", "status": "modified",
                  "patch": "@@ -1 +1 @@\n-x = 1\n+token = 'abcd1234efgh5678'\n"}
        items, omitted = pr_model.items_from(FILES + [secret])
        self.assertEqual([(i["id"], i["file"]) for i in items], [(1, "src/last.py")])
        self.assertEqual(omitted, 3)

    def test_limits_on_hunks_and_bytes(self):
        many = "".join(f"@@ -{n},1 +{n},1 @@\n-a{n}\n+b{n}\n" for n in range(1, 21))
        items, omitted = pr_model.items_from([{"filename": "m.py", "status": "modified", "patch": many}])
        self.assertEqual((len(items), omitted), (16, 4))
        big = "@@ -1,1 +1,1 @@\n-a\n+" + "x" * (pr_model.MAX_BYTES + 1) + "\n"
        items, omitted = pr_model.items_from([{"filename": "b.py", "status": "modified", "patch": big}])
        self.assertEqual((items, omitted), ([], 1))


class Scan(unittest.TestCase):
    def test_grounded_findings_and_local_json_mode(self):
        bodies = []

        def request(url, body, key, protocol):
            bodies.append(json.loads(body))
            return json.dumps({"findings": [FINDING, dict(FINDING, evidence="items.pop()")]})

        report = pr_model.scan(getter(), 7, "ollama", "qwen3:8b", request=request)
        self.assertEqual((report["sha"], report["items"], report["omitted"], report["rejected"]), (SHA, 1, 2, 1))
        self.assertEqual([(f["file"], f["line"], f["changed"]) for f in report["findings"]], [("src/last.py", 2, True)])
        self.assertEqual(report["outside"], 0)
        self.assertEqual(bodies[0]["response_format"], {"type": "json_object"})
        self.assertEqual(bodies[0]["reasoning_effort"], "none")
        self.assertFalse(report["truncated"])

    def test_samples_add_findings_once_and_survive_a_failed_sample(self):
        other_patch = PATCH + "@@ -9,2 +9,2 @@\n def first(items):\n-    return items[0]\n+    return items[1]\n"
        files = [{"filename": "src/last.py", "status": "modified", "patch": other_patch}]
        second = dict(FINDING, id=2, line=10, evidence="return items[1]", claim="Skips the first item.")
        answers = [json.dumps({"findings": [FINDING]}), "not json", json.dumps({"findings": [FINDING, second]})]
        bodies = []

        def request(url, body, key, protocol):
            bodies.append(json.loads(body))
            return answers.pop(0)

        report = pr_model.scan(getter(files=files), 7, "ollama", "m", request=request, samples=3, prompt="recall",
                               temperature=0.7)
        self.assertEqual([(f["line"], f["claim"]) for f in report["findings"]],
                         [(2, FINDING["claim"]), (10, "Skips the first item.")])
        self.assertIsNone(report["error"])
        self.assertEqual((len(bodies), bodies[0]["temperature"]), (3, 0.7))
        self.assertIn("off-by-one", bodies[0]["messages"][0]["content"])
        self.assertEqual((report["requests"], report["failed"]), (3, 1))
        self.assertIn("2 of 3 requests answered", pr_model.render(report, "o/r"))
        answers = [json.dumps({"findings": [FINDING]})] * 3
        report = pr_model.scan(getter(files=files), 7, "ollama", "m", request=lambda *a: answers.pop(), samples=3)
        self.assertIn(" · 3 samples · ", pr_model.render(report, "o/r"))

    def test_reasoning_is_asked_for_only_when_enabled(self):
        bodies = []

        def request(url, body, key, protocol):
            bodies.append(json.loads(body))
            return json.dumps({"findings": [FINDING]})

        for reason in (False, True):
            pr_model.scan(getter(), 7, "ollama", "m", request=request, reason=reason)
        plain, thinking = bodies
        self.assertEqual(plain["reasoning_effort"], "none")
        self.assertNotIn("reasoning_effort", thinking)
        self.assertEqual(thinking["response_format"], {"type": "json_object"})
        limits = [next(v for k, v in body.items() if k.startswith("max_")) for body in bodies]
        self.assertEqual(limits, [4096, pr_model.REASON_TOKENS])

    def test_only_the_reasoning_setup_repairs_a_quote(self):
        marked = json.dumps({"findings": [dict(FINDING, evidence="+" + FINDING["evidence"])]})
        for reason, count in ((False, 0), (True, 1)):
            report = pr_model.scan(getter(), 7, "ollama", "m", request=lambda *a: marked, reason=reason)
            self.assertEqual((len(report["findings"]), report["rejected"]), (count, 1 - count))

    def test_lines_that_samples_agree_on_come_first(self):
        other_patch = PATCH + "@@ -9,2 +9,2 @@\n def first(items):\n-    return items[0]\n+    return items[1]\n"
        files = [{"filename": "src/last.py", "status": "modified", "patch": other_patch}]
        second = dict(FINDING, id=2, line=10, evidence="return items[1]", claim="Skips the first item.")
        answers = [json.dumps({"findings": [FINDING, second]}), json.dumps({"findings": [second, second]}),
                   json.dumps({"findings": [second]})]
        report = pr_model.scan(getter(files=files), 7, "ollama", "m", request=lambda *a: answers.pop(0), samples=3)
        self.assertEqual([(f["line"], f["votes"]) for f in report["findings"]], [(10, 3), (2, 1)])
        body = pr_model.render(report, "o/r")
        self.assertIn("Open below: findings reported by two or more samples, with a concrete check, outside test "
                      "files, at most 5. The rest are folded.", body)
        self.assertIn("1. [` src/last.py:10 `]", body)
        self.assertIn("bug · 3 of 3 samples · Skips the first item.", body)
        self.assertNotIn("1 of 3 samples", body)
        # A line that one sample reported stays one click away, after the open findings.
        self.assertIn("<details>\n<summary>1 less certain finding</summary>", body)
        self.assertLess(body.index("Skips the first item."), body.index("<details>"), body.index("src/last.py:2 "))
        rows = body.split("\n")
        self.assertEqual(rows.count("<details>"), rows.count("</details>"))
        cut = pr_model.render(report, "o/r", limit=body.index("src/last.py:2 ") + 5)
        rows = cut.split("\n")
        self.assertEqual((rows.count("<details>"), rows.count("</details>")), (1, 1))
        self.assertIn("shortened to fit", cut)
        # A quoted tag cannot fool the cut into leaving the fold open or closing one that never opened.
        tags = lambda n, quote: dict(report["findings"][0], line=n, evidence=quote, votes=3)
        for quoted, opened, where in (("</details>", 1, "#L40"), ("<details>", 0, "#L4")):
            findings = [tags(n, quoted) for n in range(1, 60)]
            full = pr_model.render(dict(report, findings=findings), "o/r", limit=None)
            # Cut inside the fold, or inside the open findings before any fold starts.
            rows = pr_model.render(dict(report, findings=findings), "o/r", limit=full.index(where)).split("\n")
            with self.subTest(quoted=quoted):
                self.assertEqual((rows.count("<details>"), rows.count("</details>")), (opened, opened))
                notice = next(n for n, row in enumerate(rows) if "shortened to fit" in row)
                if opened:
                    self.assertLess(rows.index("</details>"), notice)
        # Without a fold there is nothing to explain.
        alone = pr_model.render(dict(report, findings=report["findings"][:1]), "o/r")
        self.assertNotIn("folded", alone)
        # With one sample there is no vote to count, so both findings stay open.
        one = pr_model.render(dict(report, samples=1, findings=[dict(f, votes=1) for f in report["findings"]]), "o/r")
        self.assertNotIn("folded", one)
        self.assertNotIn("<details>", one)

    def test_only_confident_findings_stay_open_and_at_most_five(self):
        base = dict(FINDING, file="src/last.py", votes=3)
        cases = [
            (dict(base, votes=1), False),
            (dict(base, votes=2), True),
            (dict(base, test="Verify that the index is right."), False),
            (dict(base, test="  check the loop bound"), False),
            (dict(base, test="Make sure it works."), False),
            (dict(base, test="Checksum of [1] is 1."), True),
            (dict(base, file="tests/test_last.py"), False),
            (dict(base, file="src/last.test.ts"), False),
            (dict(base, file="pkg/last_test.go"), False),
            (dict(base, file="src/__tests__/last.js"), False),
            (dict(base, file="pkg/test_last.py"), False),
            (dict(base, file="src/test/java/LastTest.java"), False),
            (dict(base, file="src/contest_last.py"), True),
            (dict(base, file="app/tests.py"), False),
            (dict(base, file="conftest.py"), False),
            (dict(base, file="src/foo/tests.rs"), False),
            (dict(base, file="app/src/androidTest/java/LastTest.java"), False),
            (dict(base, file="App/Tests/LastTests.swift"), False),
            (dict(base, file="src/last.TEST.js"), False),
            (dict(base, file="src/attest.py"), True),
            (dict(base, file="src/contests.py"), True),
            (dict(base, file="src/protests.rs"), True),
            (dict(base, file="src/myconftest.py"), True),
            (dict(base, file="src/TestUtils.java"), True),
            (dict(base, file="src/latest.py"), True),
            (dict(base, severity="risk"), True),
        ]
        for finding, expected in cases:
            with self.subTest(finding={k: finding[k] for k in ("file", "votes", "test")}):
                self.assertEqual(pr_model.confident(finding, 3), expected)
        self.assertTrue(pr_model.confident(dict(base, votes=1), 1))
        report = {"sha": SHA, "model": "m", "samples": 3, "items": 1, "rejected": 0, "omitted": 0,
                  "truncated": False, "error": None,
                  "findings": [dict(base, line=n, claim=f"Claim {n}.") for n in range(1, 8)]}
        body = pr_model.render(report, "o/r")
        self.assertLess(body.index("Claim 5."), body.index("<details>"), body.index("Claim 6."))
        self.assertIn("<summary>2 less certain findings</summary>", body)
        report["findings"] = [dict(base, votes=1, claim="Lonely.")]
        body = pr_model.render(report, "o/r")
        self.assertIn("No finding was reported by two or more samples, with a concrete check, outside test files. "
                      "The less certain ones are folded below.", body)
        self.assertLess(body.index("<details>"), body.index("Lonely."))
        # The same finding twice keeps both places, even when the cap falls between them.
        same = dict(base, claim="Twice.")
        report["findings"] = [dict(base, line=n, claim=f"Claim {n}.") for n in range(1, 5)] + [same, same]
        body = pr_model.render(report, "o/r")
        self.assertEqual(body.count("Twice."), 2)
        self.assertLess(body.index("Twice."), body.index("<details>"), body.rindex("Twice."))

    def test_large_changes_go_in_batches_with_their_own_ids_and_a_time_budget(self):
        hunk = "@@ -{n},1 +{n},1 @@\n-a{n} = 1\n+a{n} = " + "1" * 3000 + "\n"
        patch = "".join(hunk.format(n=n) for n in range(1, 9))
        files = [{"filename": "big.py", "status": "modified", "patch": patch}]
        items, _ = pr_model.items_from(files)
        groups = pr_model.batches(items)
        self.assertEqual([len(g) for g in groups], [4, 4])
        self.assertEqual([i["id"] for i in groups[1]], [1, 2, 3, 4])
        self.assertTrue(all(sum(len(i["patch"].encode()) for i in g) <= pr_model.BATCH_BYTES for g in groups))
        self.assertEqual(len(pr_model.batches(items[:1])), 1)
        bodies = []

        def request(url, body, key, protocol):
            bodies.append(json.loads(body))
            return json.dumps({"findings": []})

        report = pr_model.scan(getter(files=files), 7, "ollama", "m", request=request, samples=3)
        self.assertEqual((report["requests"], report["failed"], report["late"], report["error"]), (6, 0, 0, None))
        self.assertEqual(len(json.loads(bodies[3]["messages"][1]["content"])["items"]), 4)
        # A slow runner stops starting requests: the second batch is reported, not lost silently.
        now = [0]

        def slow(url, body, key, protocol):
            now[0] += 1500  # Each answer takes 25 minutes.
            return json.dumps({"findings": []})

        report = pr_model.scan(getter(files=files), 7, "ollama", "m", request=slow, samples=3, budget=4200,
                               clock=lambda: now[0])
        self.assertEqual((report["requests"], report["late"], report["unanswered"]), (3, 4, 0))
        self.assertGreaterEqual(report["omitted"], 4)
        self.assertIn("4 of them waited past the time limit of this job", pr_model.render(report, "o/r"))
        stalled = pr_model.scan(getter(files=files), 7, "ollama", "m", request=request, samples=3, budget=0,
                                clock=lambda: 1)
        self.assertEqual(stalled["requests"], 0)
        self.assertIn("ran out of time", stalled["error"])

    def test_a_timeout_skips_the_rest_of_its_batch_and_its_hunks_are_reported(self):
        hunk = "@@ -{n},1 +{n},1 @@\n-a{n} = 1\n+a{n} = " + "1" * 3000 + "\n"
        files = [{"filename": "big.py", "status": "modified", "patch": "".join(hunk.format(n=n) for n in range(1, 9))}]
        now, calls = [0], []
        second = {"id": 2, "line": 6, "severity": "bug", "claim": "Sixth hunk.", "evidence": "a6 = 111", "test": "t"}

        def request(url, body, key, protocol):
            calls.append(json.loads(json.loads(body)["messages"][1]["content"])["items"][0]["patch"][:12])
            if len(calls) == 1:
                now[0] += pr_model.ai_transport.LOCAL_TIMEOUT - 10  # The first request ran into the local limit.
                raise ValueError("Could not complete the request. Check the connection and provider.")
            now[0] += 60
            return json.dumps({"findings": [second]})

        report = pr_model.scan(getter(files=files), 7, "ollama", "m", request=request, samples=3,
                               clock=lambda: now[0])
        # One request for the slow batch, three for the next one.
        self.assertEqual((report["requests"], report["failed"], report["unanswered"]), (4, 1, 4))
        # Item 2 of the second batch is the sixth hunk of the file.
        self.assertEqual([(f["file"], f["line"], f["votes"]) for f in report["findings"]], [("big.py", 6, 3)])
        self.assertIn("4 hunks got no usable answer from the model", pr_model.render(report, "o/r"))
        # A failure well under the local limit is not a timeout: the batch still gets its other samples.
        # 600 seconds is above the remote limit, so this also pins the local one for a local provider.
        self.assertLess(0.9 * pr_model.ai_transport.TIMEOUT, 600)
        self.assertLess(600, 0.9 * pr_model.ai_transport.LOCAL_TIMEOUT)
        now[0], calls[:] = 0, []

        def flaky(url, body, key, protocol):
            calls.append(1)
            now[0] += 600
            raise ValueError("Could not complete the request. Check the connection and provider.")

        report = pr_model.scan(getter(files=files), 7, "ollama", "m", request=flaky, samples=3, clock=lambda: now[0])
        self.assertEqual((len(calls), report["unanswered"]), (6, 8))
        self.assertIn("Could not complete", report["error"])

    def test_each_sample_is_filtered_to_changed_lines_before_joining(self):
        # One sample quotes only the unchanged first line, another quotes it with the changed line below.
        context = dict(FINDING, line=1, evidence="def last(items):", claim="Context only.")
        spanning = dict(FINDING, line=1, evidence="def last(items):\n    return items[len(items)]")
        for order in ([context], [spanning]), ([spanning], [context]):
            answers = [json.dumps({"findings": found}) for found in order]
            report = pr_model.scan(getter(), 7, "ollama", "m", request=lambda *a, answers=answers: answers.pop(0),
                                   samples=2)
            with self.subTest(first=order[0][0]["claim"]):
                self.assertEqual([(f["line"], f["claim"]) for f in report["findings"]], [(1, FINDING["claim"])])
                self.assertEqual(report["outside"], 0)

    def test_every_sample_failing_reports_an_error(self):
        report = pr_model.scan(getter(), 7, "ollama", "m", request=lambda *a: "bad", samples=2)
        self.assertEqual(report["findings"], [])
        self.assertIn("findings list", report["error"])
        with self.assertRaisesRegex(ValueError, "1 to 5 samples"):
            pr_model.scan(getter(), 7, "ollama", "m", samples=0)
        with self.assertRaisesRegex(ValueError, "precise or recall"):
            pr_model.scan(getter(), 7, "ollama", "m", prompt="loud")

    def test_findings_on_unchanged_lines_are_counted_but_not_posted(self):
        context = dict(FINDING, line=1, evidence="def last(items):", claim="The name hides a builtin.")

        def request(url, body, key, protocol):
            return json.dumps({"findings": [FINDING, context]})

        report = pr_model.scan(getter(), 7, "ollama", "m", request=request)
        self.assertEqual(([f["line"] for f in report["findings"]], report["outside"]), ([2], 1))
        self.assertIn("1 on unchanged lines not shown", pr_model.render(report, "o/r"))

    def test_remote_providers_keep_their_payload_and_errors_post_nothing(self):
        def request(url, body, key, protocol):
            self.assertNotIn("reasoning_effort", json.loads(body))
            raise ValueError("Could not complete the request. Check the connection and provider.")

        with mock.patch("scorer.ai_providers.resolve", return_value=pr_model.ai_providers.PROVIDERS["openai"]):
            report = pr_model.scan(getter(changed=500), 7, "openai", "reviewer", request=request)
        self.assertEqual((report["findings"], report["truncated"]), ([], True))
        self.assertIn("Could not complete", report["error"])

    def test_nothing_reviewable_sends_nothing(self):
        report = pr_model.scan(getter(files=FILES[1:]), 7, "ollama", "m", request=None)
        self.assertEqual((report["items"], report["findings"]), (0, []))

    def test_a_push_between_reads_stops_the_review(self):
        heads = iter([SHA, "b" * 40])

        def get(path):
            if path.endswith("/files?per_page=100"):
                return FILES
            return {"head": {"sha": next(heads)}, "changed_files": 3}

        with self.assertRaisesRegex(ValueError, "changed while it was read"):
            pr_model.scan(get, 7, "ollama", "m")

    def test_very_long_names_are_skipped(self):
        long = {"filename": "a" * 301 + ".py", "status": "modified", "patch": PATCH}
        self.assertEqual(pr_model.items_from([long]), ([], 1))

    def test_invalid_head_or_file_list(self):
        with self.assertRaises(ValueError):
            pr_model.scan(lambda path: {"head": {"sha": "bad"}}, 7, "ollama", "m")
        with self.assertRaises(ValueError):
            pr_model.scan(lambda path: {"head": {"sha": SHA}} if "files" not in path else {}, 7, "ollama", "m")


class Render(unittest.TestCase):
    def report(self, **changes):
        finding = {"file": "src/my file.py", "line": 2, "severity": "bug", "claim": FINDING["claim"],
                   "evidence": "a = `b`", "test": "Check <script>."}
        return dict({"sha": SHA, "model": "qwen3:8b", "items": 1, "omitted": 0, "truncated": False,
                     "findings": [finding], "rejected": 2, "error": None}, **changes)

    def test_untrusted_text_cannot_mention_or_inject(self):
        body = pr_model.render(self.report(), "owner/repo")
        self.assertTrue(body.startswith(pr_model.MARKER))
        self.assertNotIn("@octocat", body)
        self.assertNotIn(" #12", body)
        self.assertNotIn("<script>", body)
        self.assertIn("`` a = `b` ``", body)
        self.assertIn("(https://github.com/owner/repo/blob/" + SHA + "/src/my%20file.py#L2)", body)
        self.assertIn("2 findings dropped as ungrounded or over the limit", body)

    def test_autolinks_entities_and_issue_shortcuts_are_broken(self):
        claim = ("See www.evil.example/login, GH-12, &commat;octocat, &num;12, https://evil.example/a, "
                 "HTTP://evil.example/b, ftp://evil.example/c, _https://evil.example/d, 1https://evil.example/e, "
                 "\u00e9https://evil.example/f and _www.evil.example/g.")
        body = pr_model.render(self.report(findings=[dict(self.report()["findings"][0], claim=claim)]), "o/r")
        for text in ("www.evil", "GH-12", "&commat;", "&num;", "://evil", "WWW.evil"):
            self.assertNotIn(text, body)
        self.assertIn("https:\u200b//evil.example/a", body)

    def test_long_comments_are_shortened_but_the_summary_keeps_everything(self):
        many = [dict(self.report()["findings"][0], claim="x" * 590, line=n) for n in range(1, 120)]
        body = pr_model.render(self.report(findings=many), "o/r")
        self.assertLessEqual(len(body), pr_model.MAX_BODY + 200)
        self.assertIn("shortened to fit", body)
        self.assertNotIn("shortened", pr_model.render(self.report(findings=many), "o/r", limit=None))

    def test_every_outcome_says_what_happened(self):
        self.assertIn("no usable answer", pr_model.render(self.report(findings=[], error="x"), "o/r"))
        self.assertIn("No reviewable change", pr_model.render(self.report(findings=[], items=0), "o/r"))
        self.assertIn("No grounded findings", pr_model.render(self.report(findings=[]), "o/r"))
        text = pr_model.render(self.report(omitted=3, truncated=True), "o/r")
        self.assertIn("3 hunks or files were not sent", text)
        self.assertIn("more files than were read", text)


class Main(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.env = {"PR_NUMBER": "7", "MODEL": "qwen3:8b", "GITHUB_REPOSITORY": "owner/repo",
                    "GITHUB_OUTPUT": str(self.dir / "out"), "GITHUB_STEP_SUMMARY": str(self.dir / "summary")}

    def test_scan_writes_output_and_publish_uses_the_model_marker(self):
        answer = json.dumps({"findings": [FINDING]})
        with mock.patch.dict(os.environ, self.env, clear=True), \
                mock.patch("scorer.pr_bot.request", getter()), \
                mock.patch("scorer.ai_transport.request", return_value=answer):
            pr_model.main("scan")
        line = (self.dir / "out").read_text().strip().splitlines()[-1]
        review = json.loads(line.removeprefix("review="))
        self.assertEqual(review["sha"], SHA)
        self.assertIn("src/last.py:2", (self.dir / "summary").read_text())
        with mock.patch.dict(os.environ, dict(self.env, REVIEW=json.dumps(review)), clear=True), \
                mock.patch("scorer.pr_bot.publish") as publish:
            pr_model.main("publish")
        publish.assert_called_once_with(7, SHA, review["body"], marker=pr_model.MARKER)
        self.assertIn("3 samples", review["body"])
        env = dict(self.env, MODEL_SAMPLES="1", MODEL_PROMPT="precise", MODEL_TEMPERATURE="none")
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("scorer.pr_bot.request", getter()), \
                mock.patch("scorer.ai_transport.request", return_value=answer) as send:
            pr_model.main("scan")
        body = json.loads(send.call_args.args[1])
        self.assertNotIn("temperature", body)
        self.assertNotIn("off-by-one", body["messages"][0]["content"])

    def test_blank_settings_use_the_defaults(self):
        answer = json.dumps({"findings": [FINDING]})
        env = dict(self.env, MODEL_SAMPLES="", MODEL_PROMPT=" ", MODEL_TEMPERATURE="", MODEL_PROVIDER="")
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("scorer.pr_bot.request", getter()), \
                mock.patch("scorer.ai_transport.request", return_value=answer) as send:
            pr_model.main("scan")
        self.assertEqual(send.call_count, 3)
        self.assertIn("127.0.0.1:11434", send.call_args.args[0])
        body = json.loads(send.call_args.args[1])
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertEqual(body["temperature"], 0.7)
        self.assertIn("off-by-one", body["messages"][0]["content"])

    def test_bad_settings_name_the_variable(self):
        for name, value in (("MODEL_SAMPLES", "three"), ("MODEL_TEMPERATURE", "hot"), ("MODEL_TEMPERATURE", "9"),
                            ("MODEL_TEMPERATURE", "nan")):
            with self.subTest(name=name, value=value), mock.patch.dict(os.environ, dict(self.env, **{name: value}),
                                                                      clear=True), \
                    mock.patch("scorer.pr_bot.request", getter()), \
                    mock.patch("scorer.ai_transport.request") as send, \
                    self.assertRaisesRegex(ValueError, name):
                pr_model.main("scan")
            send.assert_not_called()
        with mock.patch.dict(os.environ, dict(self.env, MODEL_SAMPLES="9"), clear=True), \
                mock.patch("scorer.pr_bot.request", getter()), self.assertRaises(ValueError):
            pr_model.main("scan")

    def test_a_stale_review_posts_nothing_without_failing(self):
        review = json.dumps({"sha": SHA, "body": "x"})
        with mock.patch.dict(os.environ, dict(self.env, REVIEW=review), clear=True), \
                mock.patch("scorer.pr_bot.publish", side_effect=ValueError(pr_model.STALE)), \
                mock.patch("builtins.print") as said:
            pr_model.main("publish")
        self.assertIn("Nothing was posted", said.call_args.args[0])
        with mock.patch.dict(os.environ, dict(self.env, REVIEW=review), clear=True), \
                mock.patch("scorer.pr_bot.publish", side_effect=ValueError("Too many comments.")), \
                self.assertRaisesRegex(ValueError, "Too many"):
            pr_model.main("publish")
        # The message must stay the one the publisher raises.
        self.assertIn(f'raise ValueError("{pr_model.STALE}")', Path(pr_model.pr_bot.__file__).read_text())

    def test_the_job_deadline_limits_the_budget(self):
        with mock.patch.dict(os.environ, dict(self.env, MODEL_DEADLINE="1"), clear=True), \
                mock.patch("scorer.pr_bot.request", getter()), \
                mock.patch("scorer.ai_transport.request") as send:
            pr_model.main("scan")
        send.assert_not_called()  # The deadline passed long ago, so no request starts.
        review = json.loads((self.dir / "out").read_text().strip().splitlines()[-1].removeprefix("review="))
        self.assertIn("no usable answer", review["body"])
        with mock.patch.dict(os.environ, dict(self.env, MODEL_DEADLINE="soon"), clear=True), \
                mock.patch("scorer.pr_bot.request", getter()), self.assertRaisesRegex(ValueError, "MODEL_DEADLINE"):
            pr_model.main("scan")

    def test_invalid_mode_or_number(self):
        with mock.patch.dict(os.environ, dict(self.env, PR_NUMBER="0"), clear=True), self.assertRaises(ValueError):
            pr_model.main("scan")
        with mock.patch.dict(os.environ, self.env, clear=True), self.assertRaises(ValueError):
            pr_model.main("other")


if __name__ == "__main__":
    unittest.main()
