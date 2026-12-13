# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the Homebrew entry points from a linked prefix, without requiring brew."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORMULA = (ROOT / "Formula/anti-slop.rb").read_text(encoding="utf-8")
ENTRIES = dict(re.findall(r'"(slop-[a-z]+)" +=> "(anti_slop\.\w+:\w+)"', FORMULA))


class Homebrew(unittest.TestCase):
    def test_pinned_source_and_package_commands(self):
        source = "https://github.com/Davmunrey/anti-slop-index.git"
        self.assertIn(f'url "{source}",', FORMULA)
        self.assertRegex(FORMULA, r'revision: "(?!0{40}")[0-9a-f]{40}"')
        self.assertRegex(FORMULA, r'version "\d+\.\d+\.\d+"')
        self.assertIn(f'head "{source}", branch: "main"', FORMULA)
        for dependency in ("python@3.14", "ruff", "oxlint"):
            self.assertIn(f'depends_on "{dependency}"', FORMULA)
        project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        scripts = re.findall(r'^(slop-[a-z]+) = "([^"]+)"', project, re.MULTILINE)
        self.assertEqual(ENTRIES, dict(scripts))

    def test_launchers_find_installed_files_from_an_unrelated_directory(self):
        template = textwrap.dedent(FORMULA.split("script.write <<~PYTHON\n")[1].split("      PYTHON\n")[0])
        self.assertTrue(template.startswith("#!#{python} -IBS\n"))
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            keg = root / "Cellar/anti-slop/test"
            (keg / "bin").mkdir(parents=True)
            (root / "bin").mkdir()
            package = keg / "libexec/anti_slop"
            package.mkdir(parents=True)
            for pattern in re.findall(r'"(scorer/[^"]+)"', FORMULA):
                for source in ROOT.glob(pattern):
                    destination = package / source.name
                    if source.is_dir():
                        shutil.copytree(source, destination)
                    else:
                        shutil.copyfile(source, destination)
            for name, entry in ENTRIES.items():
                module, function = entry.split(":")
                body = template.replace("#{python}", sys.executable).replace("#{mod}", module)
                body = body.replace("#{function}", function)
                for tool in ("ruff", "oxlint"):
                    body = body.replace('#{Formula["' + tool + '"].opt_bin}', str(root / "opt" / tool / "bin"))
                self.assertNotIn("#{", body)
                target = keg / "bin" / name
                target.write_text(body, encoding="utf-8")
                (root / "bin" / name).symlink_to(target)
            (root / "anti_slop.py").write_text("raise RuntimeError('wrong package')", encoding="utf-8")
            env = dict(os.environ, PYTHONPATH=work)
            options = {"cwd": work, "env": env, "text": True, "capture_output": True, "timeout": 10}
            code = subprocess.run([sys.executable, "-IBS", "bin/slop-code", "show"], check=True, **options)
            web = subprocess.run([sys.executable, "-IBS", "bin/slop-web", "show"], check=True, **options)
            score = subprocess.run([sys.executable, "-IBS", "bin/slop-score", "--list-rules"], check=True, **options)
            console = subprocess.run([sys.executable, "-IBS", "bin/slop-console", "--help"], check=True, **options)
            self.assertEqual(code.stdout, (ROOT / "scorer/coding.md").read_text(encoding="utf-8"))
            self.assertEqual(web.stdout, (ROOT / "scorer/website.md").read_text(encoding="utf-8"))
            self.assertIn("chat-style", score.stdout)
            self.assertIn("serve", console.stdout)
            self.assertTrue((package / "console/index.html").is_file())
