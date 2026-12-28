# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the spending limit and the secrets of the GPU trial without a Modal account."""
import re
import runpy
import unittest
from datetime import datetime, timedelta, timezone

from test_workflows import WORKFLOWS, job, workflow

STUDY = WORKFLOWS.parents[1] / "evals/results/2026-12-24-gpu-trial"
BUDGET = runpy.run_path(str(STUDY / "budget.py"))


def during():
    return datetime(2026, 12, 24, 13, tzinfo=timezone.utc)


class Budget(unittest.TestCase):
    def test_a_call_that_could_pass_the_limit_never_starts(self):
        store = {}
        ledger = BUDGET["Ledger"](store, limit=2.0, now=during)
        ledger.book(1.5)
        with self.assertRaises(BUDGET["OverBudget"]):
            ledger.book(0.6)
        self.assertEqual(store["spent"], 1.5)  # A refusal books nothing.
        ledger.settle(1.5, 0.4)
        ledger.book(1.6)
        self.assertAlmostEqual(ledger.spent, 2.0)

    def test_a_lost_run_stays_booked_for_the_next_one(self):
        store = {}
        BUDGET["Ledger"](store, now=during).book(5)
        self.assertEqual(BUDGET["Ledger"](store, now=during).spent, 5)
        with self.assertRaises(ValueError):
            BUDGET["Ledger"](store, now=during).book(-1)

    def test_the_trial_closes_before_the_stored_ledger_can_expire(self):
        # Modal drops an idle entry after seven days. The first one cannot be older than the approval.
        approved = datetime(2026, 12, 24, tzinfo=timezone.utc)
        self.assertLess(BUDGET["END"] - approved, timedelta(days=7))
        with self.assertRaises(BUDGET["OverBudget"]):
            BUDGET["Ledger"]({}, now=lambda: BUDGET["END"]).book(0.01)
        BUDGET["Ledger"]({}, now=lambda: approved).book(0.01)

    def test_the_client_output_call_takes_no_arguments(self):
        # CI has no Modal client. In the pinned version an argument here stops the run after money is booked.
        self.assertIn("modal.enable_output()", (STUDY / "gpu.py").read_text(encoding="utf-8"))

    def test_a_long_answer_does_not_need_the_network_of_the_container(self):
        # Modal sends the answer of a spawned call through a file store when it passes 8 KiB. The container has no
        # network, so that answer was lost after the money was spent.
        source = (STUDY / "gpu.py").read_text(encoding="utf-8")
        self.assertIn("block_network=True", source)
        self.assertNotIn(".spawn(", source)

    def test_the_limit_stays_under_the_approved_amount(self):
        self.assertLessEqual(BUDGET["LIMIT"], 21.68 + 7)  # Booked before the last approval, plus that approval.
        # The dearest call the script can book must fit, or the largest model could never run.
        source = (STUDY / "gpu.py").read_text(encoding="utf-8")
        seconds = sum(int(n) * 60 for n in re.findall(r"^(?:STARTUP|THINK_CALL|QUEUE) = (\d+) \* 60", source, re.MULTILINE))
        self.assertLess(seconds * max(BUDGET["rate"](gpu) for gpu in BUDGET["GPUS"]), BUDGET["LIMIT"] / 4)

    def test_a_sample_takes_every_case_once_and_the_languages_in_turn(self):
        groups = {"py": list(range(1, 19)), "go": [19, 20, 21], "rs": [22, 23, 24, 25]}
        order = BUDGET["draw"](groups)
        self.assertEqual(sorted(order), list(range(1, 26)))
        for start in (0, 3, 6):  # The first nine cases hold three of each.
            self.assertEqual({name for name in groups for case in order[start:start + 3] if case in groups[name]}, set(groups))
        self.assertEqual(order, BUDGET["draw"](dict(reversed(groups.items()))))

    def test_a_model_must_be_listed_and_fit_the_gpu(self):
        BUDGET["pick"]("qwen3:14b", "A10")
        for model, gpu in (("qwen4:35b-a3b", "A10"), ("other:1b", "A10"), ("qwen3:14b", "H200")):
            with self.subTest(model=model, gpu=gpu), self.assertRaises(ValueError):
                BUDGET["pick"](model, gpu)


class Secrets(unittest.TestCase):
    def test_only_one_step_of_a_manual_run_on_main_sees_them(self):
        flow = workflow("gpu-trial")
        triggers = flow.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
        self.assertEqual(re.findall(r"^  (\w+):", triggers, re.MULTILINE), ["workflow_dispatch"])
        self.assertIn("\npermissions:\n  contents: read\n\n", flow)
        self.assertNotIn(": write", flow)
        for name in ("prepare", "gpu"):
            self.assertRegex(job(flow, name), r"(?m)^    if: .*github\.ref == 'refs/heads/main'")
        self.assertNotIn("secrets.", job(flow, "prepare"))
        steps = [s for s in re.split(r"^      - ", flow, flags=re.MULTILINE) if "secrets." in s]
        self.assertEqual(len(steps), 1)
        self.assertEqual(re.findall(r"secrets\.(\w+)", steps[0]), ["MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"])
        self.assertNotIn("set -x", flow)

    def test_no_other_workflow_reads_them(self):
        for path in WORKFLOWS.glob("*.y*ml"):
            if path.name != "gpu-trial.yml":
                self.assertNotIn("MODAL_", path.read_text(encoding="utf-8"), path.name)

    def test_the_choices_match_the_budget_and_leave_out_the_older_frozen_sets(self):
        flow = workflow("gpu-trial")
        models, gpus, sets = (re.search(rf"\n      {name}:\n.*?options: \[(.+?)\]", flow, re.DOTALL)[1]
                              for name in ("model", "gpu", "set"))
        self.assertEqual(re.findall(r"'(.+?)'", models), list(BUDGET["MODELS"]))
        self.assertEqual(gpus.split(", "), list(BUDGET["GPUS"]))
        source = (STUDY / "gpu.py").read_text(encoding="utf-8")
        for text in (sets, source):
            self.assertNotIn("holdout", text)
            self.assertNotRegex(text, r"introduced(?:$|[\",\]])|2026-12-15")

    def test_only_the_final_setup_may_read_the_frozen_set(self):
        final = {"action": "sample", "model": "qwen3.8:27b", "think": True, "samples": 1}
        BUDGET["allow"]("introduced-frozen", **final)
        BUDGET["allow"]("introduced-dev", **dict(final, action="full"))
        for change in ({"action": "full"}, {"action": "smoke"}, {"model": "qwen3:14b"}, {"think": False}, {"samples": 3}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                BUDGET["allow"]("introduced-frozen", **dict(final, **change))
        # The check has to come before the first booking.
        source = (STUDY / "gpu.py").read_text(encoding="utf-8")
        self.assertIn("budget.allow(", source)
        self.assertLess(source.index("budget.allow("), source.index("summary = trial("))

    def test_the_client_is_installed_from_digests(self):
        pins = (STUDY / "requirements.txt").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^[\w.-]+==\S+ \\$", pins, re.MULTILINE)),
                         len(re.findall(r"^    --hash=sha256:[0-9a-f]{64}$", pins, re.MULTILINE)))
        self.assertIn("--require-hashes", workflow("gpu-trial"))


if __name__ == "__main__":
    unittest.main()
