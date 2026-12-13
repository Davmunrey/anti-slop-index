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
from unittest.mock import patch

from scorer import business, repair, web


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

    def test_only_the_reviewed_proposal_can_be_applied(self):
        self.path.chmod(0o750)
        mode = self.path.stat().st_mode
        report = json.loads(self.run_cli('--json'))
        self.assertEqual(self.run_cli('--apply', report['sha256'], status=2), 'incomplete\n')
        self.assertEqual(self.path.read_text(), self.original)
        expected = report['proposed_sha256']
        with self.assertRaises(SystemExit) as conflict:
            self.run_cli('--apply', expected, '--patch')
        self.assertEqual(conflict.exception.code, 2)
        applied = json.loads(self.run_cli('--apply', expected, '--json'))
        self.assertEqual(applied, dict(report, status='applied'))
        self.assertEqual(self.path.stat().st_mode, mode)
        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(), expected)
        self.assertEqual(self.run_cli('--apply', expected), 'clean\n')
        self.assertEqual(self.run_cli(), 'clean\n')
        self.path.write_bytes(self.original.encode())
        self.assertIn('applied < → <=', self.run_cli('--apply', expected))

    def test_changed_files_failed_writes_and_ambiguous_edits_do_not_get_installed(self):
        expected = json.loads(self.run_cli('--json'))['proposed_sha256']
        with patch.object(repair.os, 'replace', side_effect=PermissionError):
            self.assertEqual(self.run_cli('--apply', expected, status=2), 'incomplete\n')
        with patch.object(repair.os.path, 'samestat', return_value=False):
            self.assertEqual(self.run_cli('--apply', expected, status=2), 'incomplete\n')
        original_read = repair._read
        def change_on_second_read(target):
            reads = iter((b'', b' '))

            def changed(path, limit):
                data = original_read(path, limit)
                return data + next(reads) if path.name == target else data

            return changed

        for name in (business.MANIFEST, self.path.name):
            with patch.object(repair, '_read', side_effect=change_on_second_read(name)):
                self.assertEqual(self.run_cli('--apply', expected, status=2), 'incomplete\n')
        self.assertEqual(self.path.read_text(), self.original)
        self.assertEqual(set(Path.cwd().iterdir()), {self.path.absolute(), Path(business.MANIFEST).absolute()})
        link = Path('linked.ts')
        os.link(self.path, link)
        self.assertEqual(self.run_cli('--apply', expected, status=2), 'incomplete\n')
        link.unlink()
        self.cases.pop()
        self.assertEqual(self.run_cli('--apply', expected, status=1), 'no-proposal\n')
        self.assertEqual(self.path.read_text(), self.original)

    def test_failed_verification_of_staged_bytes_leaves_source_intact(self):
        raw = self.original.encode()
        manifest = Path(business.MANIFEST)
        self.run_cli('--json')
        trusted = manifest.read_bytes()
        with self.assertRaises(ValueError):
            repair._install(self.path, raw, raw, manifest, trusted, business.parse(trusted)[self.path.name])
        self.assertEqual(self.path.read_bytes(), raw)

    def test_malformed_and_oversize(self):
        for source in (b'\x00\n', b'\xff', b'a' * 17000, b'bad\n', b'a',
                       b'// ' + b'< ' * 17 + b'\n' + self.original.encode()):
            self.path.write_bytes(source)
            self.assertEqual(self.run_cli(status=2), 'incomplete\n')
        Path('directory').mkdir()
        for bad in ('missing.ts', '../export.ts', 'directory'):
            self.path = Path(bad)
            self.assertEqual(self.run_cli('--patch', status=2), '')
