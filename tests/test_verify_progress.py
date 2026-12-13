# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify integer fixed points without importing or executing a reviewed file."""
import ast
import unittest
from unittest.mock import patch

from scorer.verify_progress import inspect_progress


def sites(src):
    return [(node.lineno, ast.get_source_segment(src, node)) for node in inspect_progress(ast.parse(src))]


class ProgressTests(unittest.TestCase):
    def test_integer_recurrences_and_private_counters(self):
        src = ('def strip(bits: int):\n'
               '    """Reduce a bit mask."""\n'
               '    passes = 0\n'
               '    while bits > 0:\n'
               '        bits = bits | (bits - 1)\n'
               '        passes += 1\n'
               '    return passes')
        self.assertEqual(sites(src), [(5, 'bits = bits | (bits - 1)')])
        self.assertEqual(sites(src.replace('|', '^')), [(5, 'bits = bits ^ (bits - 1)')])
        self.assertEqual(sites(src.replace('|', '&')), [])
        for change in ('bits = bits & (bits - 1)', 'bits //= 2', 'bits -= 1', 'bits = bits % 1',
                       'bits = read()', 'bits %= 0', 'bits = 2 ** bits', 'bits *= 0'):
            self.assertEqual(sites(src.replace('bits = bits | (bits - 1)', change)), [], change)
        for condition in ('bits and passes < 2', 'bits or passes < 2', '0 < bits < 3'):
            self.assertEqual(sites(src.replace('bits > 0', condition)), [], condition)
        self.assertEqual(sites(src.replace('passes += 1', 'passes += 1; passes += 2')), [])

    def test_overwritten_progress_and_nonlocal_effects(self):
        src = 'def f(n, /):\n    while n:\n        n -= 2\n        n += 2'
        self.assertEqual(sites(src), [(4, 'n += 2')])
        self.assertEqual(sites(src.replace('n -= 2', 'n = 0')), [(4, 'n += 2')])
        for line in ('return n', 'break', 'raise Exception', 'continue', 'queue.append(n)', 'sys.exit()',
                     'x, y = 1, 2', 'if n: return n', 'n -= 1', 'return open("not-a-file")'):
            self.assertEqual(sites(src.replace('n -= 2', line)), [], line)
        self.assertEqual(sites(src.replace('n -= 2', 'n = unknown')), [])
        self.assertEqual(sites(src.replace('n, /', 'n: float')), [])
        self.assertEqual(sites(src.replace('n, /', 'a, b, n')), [])
        self.assertEqual(sites(src.replace('n -= 2', 'n = ' + '1 + ' * 60 + '0')), [])
        self.assertEqual(sites('def ok(stop): return stop'), [])
        self.assertEqual(sites('def f():\n    n = 7\n    while n: n %= 3'), [(3, 'n %= 3')])

    def test_inclusive_singleton_or_stalled_half_open_interval(self):
        src = ('def locate(values: list[int], key: int):\n'
               '    a = 0\n'
               '    b = len(values)\n'
               '    while a <= b:\n'
               '        p = a + (b - a) // 2\n'
               '        if values[p] == key and p == 0: return p\n'
               '        elif values[p] > key: b = p\n'
               '        else: a = p + 1')
        self.assertEqual(sites(src), [(4, 'a <= b')])
        good = src.replace('a <= b', 'a < b')
        self.assertEqual(sites(good), [])
        bad = good.replace('a = p + 1', 'a = p')
        self.assertEqual(sites(bad), [(8, 'a = p')])
        self.assertEqual(sites(bad.replace('a + (b - a) // 2', '(a + b) // 2')), [(8, 'a = p')])
        self.assertEqual(sites(src.replace('list[int]', 'list[str]')), [])
        self.assertEqual(sites('from mod import *\n' + src), [])
        self.assertEqual(sites('len = other\n' + src), [])
        self.assertEqual(sites(src.replace('values[p]', 'values[p + 3]')), [])
        self.assertEqual(sites(src.replace('a <= b', 'a < b or b < a').replace('list[int]', 'tuple')), [])

    def test_no_execution_or_guessing_at_opaque_state(self):
        src = 'def f(n):\n    while n != 0: n = external(n)'
        with patch('builtins.eval', side_effect=AssertionError), patch('subprocess.Popen', side_effect=AssertionError):
            for value in ('external(n)', 'n.value', 'n[0]', 'len(n)', 'n * n', 'n + True', '1.0', '9' * 100):
                self.assertEqual(sites(src.replace('external(n)', value)), [], value)
