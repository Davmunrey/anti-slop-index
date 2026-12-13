# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the console image inputs without requiring Docker on developer machines."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = (ROOT / "Dockerfile").read_text(encoding="utf-8")
COMPOSE = (ROOT / "compose.yaml").read_text(encoding="utf-8")


class ConsoleContainer(unittest.TestCase):
    def test_only_publish_on_loopback_and_keep_data_outside_the_image(self):
        ports = re.findall(r"^    ports:\n((?:      - .+\n)+)", COMPOSE, re.MULTILINE)
        self.assertEqual(ports, ['      - "127.0.0.1:8787:8787"\n'])
        self.assertIn("read_only: true", COMPOSE)
        self.assertIn("cap_drop: [ALL]", COMPOSE)
        self.assertIn("no-new-privileges:true", COMPOSE)
        self.assertIn("- console-data:/data", COMPOSE)
        self.assertIn("ANTI_SLOP_DB=/data/console.sqlite3", IMAGE)
        self.assertIn("install -d -m 0700 -o 10001 -g 10001 /data", IMAGE)
        self.assertIn("USER 10001:10001", IMAGE)
        self.assertIn("http://127.0.0.1:8787/health", IMAGE)

    def test_initialize_then_recover_using_only_image_files_and_stdlib(self):
        patterns = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
        self.assertEqual(patterns[0], "**")
        self.assertEqual(set(patterns[1:]), {
            "!LICENSE", "!LICENSE-CODE", "!NOTICE", "!scorer/*.py", "!scorer/rules/*.json",
            "!scorer/console/*.html", "!scorer/console/*.css", "!scorer/console/*.js", "!scorer/console/*.svg",
        })
        self.assertIn('ENTRYPOINT ["python", "-m", "scorer.console"]', IMAGE)
        self.assertIn('CMD ["serve", "--host", "0.0.0.0", "--port", "8787"]', IMAGE)
        with tempfile.TemporaryDirectory() as work:
            for pattern in patterns[1:]:
                for source in ROOT.glob(pattern[1:]):
                    dest = Path(work) / source.relative_to(ROOT)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, dest)
            db = Path(work) / "console.sqlite3"
            env = dict(os.environ, ANTI_SLOP_DB=str(db))
            # Ignore PYTHONPATH and site-packages so a local install cannot mask a missing image file.
            options = {"cwd": work, "env": env, "text": True, "capture_output": True, "timeout": 10}
            init = subprocess.run([sys.executable, "-ES", "-m", "scorer.console", "init", "Test team"],
                                  check=True, **options)
            self.assertTrue(db.is_file())
            recover = subprocess.run([sys.executable, "-ES", "-m", "scorer.console", "recover", "Test team"],
                                     check=True, **options)
            for run in (init, recover):
                self.assertTrue(re.fullmatch(r"asi_[A-Za-z0-9_-]{43}\n", run.stdout))
                self.assertFalse(run.stdout.strip() in run.stderr)
            self.assertFalse(init.stdout == recover.stdout)
