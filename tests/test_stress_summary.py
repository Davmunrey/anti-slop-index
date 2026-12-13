# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Retain the cause of an unsuccessful cloud stress run without request data."""
import io
import json
import unittest
from contextlib import redirect_stderr

from console_stress import exit_status


class StressSummary(unittest.TestCase):
    def test_only_aggregate_failure_counts_reach_the_error_stream(self):
        for busy, dropped, restart in [(0, 0, True), (1, 0, True), (0, 2, True), (0, 0, False)]:
            with self.subTest(busy=busy, dropped=dropped, restart=restart):
                stream = io.StringIO()
                phases = [{"phase": "steady", "responses": {"200": 144}, "busy_attempts": {}},
                          {"phase": "burst", "busy_attempts": {"admission": busy, "extra": "do not log"},
                           "responses": {"disconnected": dropped, "503": busy, "private": "do not log"}}]
                with redirect_stderr(stream):
                    code = exit_status(dict(phases=phases, stored=105, receipts=105,
                                            restart=restart, extra="do not log"))
                self.assertEqual(code, int(bool(busy or dropped or not restart)))
                if not code:
                    self.assertEqual(stream.getvalue(), "")
                    continue
                self.assertEqual(json.loads(stream.getvalue()), {
                    "restart": restart, "receipts": 105, "stored": 105,
                    "phases": [{"phase": "steady", "disconnected": 0, "503": 0,
                                "busy_attempts": {"admission": 0, "store_slot": 0, "sqlite": 0}},
                               {"phase": "burst", "disconnected": dropped, "503": busy,
                                "busy_attempts": {"admission": busy, "store_slot": 0, "sqlite": 0}}]})
