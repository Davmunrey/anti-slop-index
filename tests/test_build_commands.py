# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise both build commands against a disposable one-entry catalog."""
import io
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_index as index  # noqa: E402
import build_site as site  # noqa: E402
import common  # noqa: E402


class BuildCommands(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        catalog = root / "index"
        config = common.load_config()
        code = next(domain for domain in config["domains"] if domain["id"] == "code")
        code["note"] = "Read the sample report before running the linter."
        common.write_entry(catalog / "domains.json", config)
        common.write_entry(catalog / "code/example--lint.json", {
            "repo": "example/lint", "domain": "code", "kind": "linter", "tier": "notable",
            "evidence": "tests", "license": "MIT", "added": "2026-02-01",
            "stats": {"checked": "2026-02-01", "stars": 500},
            "summary": "Finds repeated checks.", "verdict": "Points to the first check.",
        })
        stack.enter_context(patch.object(common, "INDEX_DIR", catalog))
        stack.enter_context(patch.multiple(index, README=root / "README.md", INDEX_DIR=catalog,
                                           OVERVIEW=catalog / "README.md", RESULTS_DIR=root / "results"))
        stack.enter_context(patch.multiple(site, ROOT=root, DOCS=root / "docs", ASSETS=root / "assets"))
        index.README.write_text(f"Intro\n{index.START}\nstale\n{index.END}\nClosing note\n")
        index.OVERVIEW.write_text(f"Guide\n{index.AREAS_START}\n{index.AREAS_END}\n")

    def invoke(self, module, *args, status=0):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", [module.__name__, *args]), redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(module.main(), status)
        if status:
            self.assertEqual(out.getvalue(), "")
            return err.getvalue()
        self.assertEqual(err.getvalue(), "")
        return out.getvalue()

    def test_incomplete_markers_stop_the_build_before_any_writes(self):
        original = index.README.read_bytes()
        index.OVERVIEW.write_text(index.AREAS_START)
        error = self.invoke(index, status=2)
        self.assertIn(str(index.OVERVIEW.relative_to(index.README.parent)), error)
        self.assertIn(index.AREAS_END, error)
        self.assertEqual(index.README.read_bytes(), original)
        self.assertFalse((index.INDEX_DIR / "code.md").exists())
        index.README.unlink()
        self.assertIn(index.START, self.invoke(index, "--check", status=2))

    def test_index_check_is_read_only_and_rebuild_prunes_only_generated_pages(self):
        orphan, notes, area = (index.INDEX_DIR / name for name in ("gone.md", "notes.md", "code.md"))
        orphan.write_text(index.PAGE_NOTE.format(id="gone"))
        notes.write_text("Keep these notes.")
        errors = self.invoke(index, "--check", status=1)
        for path in (index.README, index.OVERVIEW, orphan, area):
            self.assertIn(str(path.relative_to(index.README.parent)), errors)
        self.assertTrue(orphan.exists())
        self.assertFalse(area.exists())
        self.assertIn("stale", index.README.read_text())

        self.invoke(index)
        self.assertFalse(orphan.exists())
        self.assertEqual(notes.read_text(), "Keep these notes.")
        readme = index.README.read_text(encoding="utf-8")
        self.assertTrue(readme.startswith("Intro\n") and readme.endswith("Closing note\n"))
        self.assertIn("index/code.md", readme)
        self.assertIn("(code.md)", index.OVERVIEW.read_text(encoding="utf-8"))
        page = area.read_text(encoding="utf-8")
        self.assertIn("example/lint", page)
        self.assertIn("Read the sample report before running the linter.", page)
        self.assertEqual(self.invoke(index, "--check"), "")

    def test_site_checks_missing_and_changed_outputs_then_repairs_them(self):
        site.ASSETS.mkdir()
        image = b"\x89PNG\r\n\x1a\n\xff"
        (site.ASSETS / "social-preview.png").write_bytes(image)
        self.invoke(site)
        page = site.DOCS / "directory/index.html"
        preview = site.DOCS / "social-preview.png"
        self.assertIn("example/lint", page.read_text(encoding="utf-8"))
        self.assertEqual((site.DOCS / ".nojekyll").read_bytes(), b"")
        self.assertEqual(preview.read_bytes(), image)
        page.unlink()
        preview.write_bytes(b"old")
        errors = self.invoke(site, "--check", status=1)
        for path in (page, preview):
            self.assertIn(str(path.relative_to(site.ROOT)), errors)
        self.assertNotIn("feed.xml", errors)
        self.assertFalse(page.exists())
        self.assertEqual(preview.read_bytes(), b"old")

        self.invoke(site)
        self.assertIn("example/lint", page.read_text(encoding="utf-8"))
        self.assertEqual(preview.read_bytes(), image)
        self.assertEqual(self.invoke(site, "--check"), "")
        self.assertIn("already up to date", self.invoke(site))
