# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the proposal, abstentions, and exact patch printed by the CLI."""
from contextlib import redirect_stdout, redirect_stderr
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from scorer import business, web


class Repairs(unittest.TestCase):
    def setUp(self):
        old = Path.cwd()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, old)
        os.chdir(temp.name)
        self.path = Path('export.ts')
        self.original = 'export const limit = (x: number) => x < 100;\n'
        self.path.write_bytes(self.original.encode())
        self.cases = [dict(file=self.path.name, function='limit', args=[x], expected=x <= 100)
                      for x in (99, 100, 101)]

    def run_cli(self, *args, status=0):
        Path(business.MANIFEST).write_text(json.dumps(dict(version=1, cases=self.cases)))
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            self.assertEqual(web.code_main(['repair', str(self.path), *args]), status, stderr.getvalue())
        return stdout.getvalue()

    def test_patch_replays_and_hash_matches(self):
        report = json.loads(self.run_cli('--json'))
        self.assertEqual(report['failed'], [2])
        self.assertEqual(report['rechecked'], 3)
        self.assertNotIn('limit', json.dumps(report))
        self.assertIn('export.ts:1', self.run_cli())
        delta = self.run_cli('--patch')
        self.assertEqual(self.path.read_bytes(), self.original.encode())
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(), report['sha256'])
        revised = self.original.replace('<', '<=')
        self.assertEqual(delta, '--- a/export.ts\n+++ b/export.ts\n@@ -1 +1 @@\n-'
                         + self.original + '+' + revised)
        self.path.write_bytes(revised.encode())
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(), report['proposed_sha256'])
        self.assertEqual(self.run_cli(), 'clean\n')
        self.assertEqual(self.run_cli('--patch'), '')

    def test_python_and_javascript(self):
        for name, source in [('limit.py', 'def limit(x): return x >= 100\n'),
                             ('limit.js', 'export const limit = x => x >= 100;\n')]:
            self.path = Path(name)
            self.path.write_bytes(source.encode())
            for case in self.cases:
                case.update(file=name, expected=case['args'][0] > 100)
            self.assertIn('x > 100', self.run_cli('--patch'))

    def test_ambiguous_or_impossible(self):
        self.path = Path('limit.py')
        for case in self.cases:
            case.update(file=self.path.name)
        for expr in ('x < 100 or x < 100', 'x == 99', 'x < 50 or x == 99'):
            self.path.write_text('def limit(x): return ' + expr + '\n')
            self.assertEqual(self.run_cli('--patch', status=1), '')
            self.assertEqual(self.run_cli(status=1), 'no-proposal\n')

    def test_missing_neighbors(self):
        self.cases.pop()
        self.assertEqual(self.run_cli(status=1), 'no-proposal\n')
        self.cases[0]['args'] = [True]
        self.assertEqual(self.run_cli(status=2), 'incomplete\n')

    def test_malformed_and_oversize(self):
        for source in (b'\x00\n', b'\xff', b'a' * 17000, b'bad\n', b'a',
                       b'// ' + b'< ' * 17 + b'\n' + self.original.encode()):
            self.path.write_bytes(source)
            self.assertEqual(self.run_cli(status=2), 'incomplete\n')
        Path('directory').mkdir()
        for bad in ('missing.ts', '../export.ts', 'directory'):
            self.path = Path(bad)
            self.assertEqual(self.run_cli('--patch', status=2), '')
