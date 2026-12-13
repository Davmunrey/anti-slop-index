# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest a single boundary edit only when the examples distinguish it."""
import argparse
from difflib import unified_diff
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

from . import business

_BOUNDARY = re.compile(r"(?<![=<>!])([<>]=?)(?![=<>])")
_LIMIT = 16384


def _read(path, limit):
    if any(parent.is_symlink() for parent in path.parents) or not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError
    return raw


def _surrounded(cases, results):
    """For every failing input require two passing controls one integer away."""
    passing = {business.input_key(c) for i, c in cases if results[i] == 'match'}
    for i, case in cases:
        if results[i] != 'mismatch':
            continue
        args = case['args']
        for pos, value in enumerate(args):
            if type(value) is int and all(
                business.input_key(dict(case, args=args[:pos] + [value + offset] + args[pos+1:])) in passing
                for offset in (-1, 1)
            ):
                break
        else:
            return False
    return True


def _check(source, cases):
    return business.apply({'status': 'passed', 'findings': []}, source.encode(), cases)


def _install(path, raw, edited, manifest, trusted, cases):
    """Recheck the staged bytes and both inputs before replacing one local file."""
    meta = path.lstat()
    if (meta.st_nlink != 1 or not meta.st_mode & stat.S_IWUSR
            or meta.st_mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX)):
        raise ValueError
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    staged = Path(handle.name)
    try:
        with handle:
            handle.write(edited)
        candidate = _read(staged, _LIMIT)
        if candidate != edited or any(v != 'match' for v in _check(candidate.decode(), cases).values()):
            raise ValueError
        staged.chmod(stat.S_IMODE(meta.st_mode))
        if _read(manifest, business.LIMIT) != trusted or _read(path, _LIMIT) != raw:
            raise ValueError
        current = path.lstat()
        if not os.path.samestat(meta, current) or current.st_ctime_ns != meta.st_ctime_ns:
            raise ValueError
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


def propose(filename, contracts, *, apply_sha=None):
    path = Path(filename)
    if (not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_./-]{0,511}', filename)
            or path.as_posix() != filename or '..' in path.parts or '.git' in filename.lower().split('/')):
        raise ValueError
    manifest = Path(contracts)
    trusted = _read(manifest, business.LIMIT)
    cases = business.parse(trusted)[filename]
    raw = _read(path, _LIMIT)
    source = raw.decode('utf-8')
    if not source.endswith('\n') or any(not c.isprintable() and c not in '\t\n' for c in source):
        raise ValueError
    results = _check(source, cases)
    if 'unknown' in results.values():
        raise ValueError
    failed = [i for i in results if results[i] == 'mismatch']
    report = dict(file=filename, sha256=sha256(raw).hexdigest(), checked=len(cases), failed=failed,
                  status='no-proposal' if failed else 'clean')
    if not failed or not _surrounded(cases, results):
        return report, ''
    candidates = list(_BOUNDARY.finditer(source))
    if len(candidates) > 16:
        raise ValueError
    winner = None
    for match in candidates:
        old = match[0]
        new = old[0] if len(old) == 2 else old + '='
        edited = source[:match.start()] + new + source[match.end():]
        after = _check(edited, cases)
        if all(result == 'match' for result in after.values()):
            if winner is not None:
                return report, ''
            winner = (match, new, edited)
    if winner is None:
        return report, ''
    match, new, edited = winner
    report.update(status='proposed', line=source.count('\n', 0, match.start()) + 1,
                  before=match[0], after=new, rechecked=len(cases),
                  proposed_sha256=sha256(edited.encode()).hexdigest())
    if apply_sha is not None:
        if apply_sha != report['proposed_sha256']:
            raise ValueError
        _install(path, raw, edited.encode(), manifest, trusted, cases)
        report['status'] = 'applied'
        return report, ''
    delta = unified_diff(source.splitlines(True), edited.splitlines(True), 'a/' + filename, 'b/' + filename)
    return report, ''.join(delta)


def main(argv):
    parser = argparse.ArgumentParser(prog='slop-code repair',
                                     description='Preview a checked comparison edit. Only --apply writes a file.')
    parser.add_argument('file', help='One project-relative .py, .js or .ts file.')
    parser.add_argument('--contracts', default=business.MANIFEST)
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--patch', action='store_true', help='Print the local Git patch, including source.')
    output.add_argument('--json', action='store_true')
    parser.add_argument('--apply', metavar='PROPOSED_SHA256', help='Install the exact edit previewed with --json.')
    args = parser.parse_args(argv)
    if args.patch and args.apply is not None:
        parser.error('Choose either --patch or --apply.')
    try:
        report, delta = propose(args.file, args.contracts, apply_sha=args.apply)
    except (OSError, KeyError, ValueError):
        report, delta = {'status': 'incomplete'}, ''
    if args.patch:
        if not delta:
            print(report['status'], file=sys.stderr)
        else:
            sys.stdout.write(delta)
    elif args.json:
        print(json.dumps(report))
    elif report['status'] == 'applied':
        print('{file}:{line}  applied {before} → {after}  {rechecked} examples rechecked. '
              'Run your project tests.'.format(**report))
    elif delta:
        print('{file}:{line}  {before} → {after}  {rechecked} examples rechecked. '
              'Review with --patch and run your tests.'.format(**report))
    else:
        print(report['status'])
    return {'incomplete': 2, 'no-proposal': 1}.get(report['status'], 0)
