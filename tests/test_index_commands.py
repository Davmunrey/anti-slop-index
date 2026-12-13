# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Offline tests for adding entries, refreshing metadata and sampling false positives."""
import io
import json
import runpy
import sys
import tempfile
import unittest
import urllib.error
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import common  # noqa: E402
import false_positives  # noqa: E402
import new_entry  # noqa: E402
import refresh_stats  # noqa: E402


class RepositoryMetadata(unittest.TestCase):
    def test_environment_precedence_and_optional_cli_fallback(self):
        env = {"GITHUB_TOKEN": "fixture-one", "GH_TOKEN": "fixture-two"}
        with patch.object(common.os, "environ", env), patch.object(common.shutil, "which", return_value="/usr/bin/gh") as which, \
                patch.object(common.asyncio, "create_subprocess_exec") as run:
            self.assertEqual(common._token(), "fixture-one")
            del env["GITHUB_TOKEN"]
            self.assertEqual(common._token(), "fixture-two")
            run.assert_not_called()
            env.clear()
            child = Mock(returncode=0, communicate=AsyncMock(return_value=(b"fixture-three\n", None)))
            run.return_value = child
            self.assertEqual(common._token(), "fixture-three")
            self.assertEqual(run.call_args.args, ("/usr/bin/gh", "auth", "token", "--hostname", "github.com"))
            child.returncode = 1
            self.assertIsNone(common._token())
            child.returncode = None
            child.communicate.side_effect = common.asyncio.TimeoutError
            child.wait = AsyncMock()
            self.assertIsNone(common._token())
            child.kill.assert_called_once()
            child.wait.assert_awaited_once()
            which.return_value = None
            self.assertIsNone(common._token())
            which.return_value = "/usr/bin/gh"
            run.side_effect = FileNotFoundError()
            self.assertIsNone(common._token())

    def test_only_a_404_means_the_repository_is_missing(self):
        url = "https://api.github.com/repos/example/lib"
        with patch.object(common, "_token", return_value="fixture"), \
                patch.object(common.urllib.request, "build_opener") as build:
            fetch = build.return_value.open
            fetch.side_effect = urllib.error.HTTPError(url, 404, "Missing", {}, io.BytesIO())
            self.assertIsNone(common.repo_stats("example/lib"))
            self.assertTrue(fetch.side_effect.closed)
            request = fetch.call_args.args[0]
            self.assertEqual(request.full_url, url)
            self.assertEqual(request.get_header("Authorization"), "Bearer fixture")
            fetch.side_effect = urllib.error.HTTPError(url, 503, "Unavailable", {}, io.BytesIO())
            with self.assertRaises(urllib.error.HTTPError) as error:
                common.repo_stats("example/lib")
            self.assertEqual(error.exception.code, 503)
            self.assertTrue(error.exception.closed)

    def test_distinguishes_unrecognized_and_missing_licenses(self):
        data = {"full_name": "Example/Lib", "stargazers_count": 12, "description": None,
                "pushed_at": "2026-03-08T01:02:03Z", "license": {"spdx_id": "NOASSERTION"}}
        with patch.object(common, "github_get", return_value=data) as get:
            self.assertEqual(common.repo_stats("example/lib"), {
                "full_name": "Example/Lib", "stars": 12, "description": "",
                "license": "custom", "pushed": "2026-03-08", "archived": False,
            })
            get.assert_called_once_with("repos/example/lib")
            data.update(license=None, pushed_at=None)
            stats = common.repo_stats("example/lib")
            self.assertIsNone(stats["license"])
            self.assertEqual(stats["pushed"], "")


class CommandCase(unittest.TestCase):
    def invoke(self, module, *args):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", [module.__file__, *args]), patch.object(sys, "path", sys.path.copy()), \
                redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as result:
            runpy.run_path(module.__file__, run_name="__main__")
        return result.exception.code, out.getvalue(), err.getvalue()


class IndexCommands(CommandCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        common.write_entry(self.root / "domains.json", common.load_config())
        stack.enter_context(patch.object(common, "INDEX_DIR", self.root))

    def command(self, module, *args, replies):
        with patch.object(common, "repo_stats", side_effect=replies.__getitem__) as lookup:
            result = self.invoke(module, *args)
        self.assertEqual(lookup.call_count, len(replies))
        return result

    def test_help_lists_required_options_without_a_lookup_or_write(self):
        status, out, err = self.command(new_entry, "--help", replies={})
        self.assertEqual((status, err), (0, ""))
        for option in ("--domain", "--kind", "--path"):
            self.assertIn(option, out)
        self.assertEqual(common.load_entries(), [])

    def test_folder_entry_uses_canonical_name_and_keeps_editorial_fields_pending(self):
        live = {"full_name": "Example/Tools", "license": None, "description": "é" * 130,
                "stars": 41, "pushed": "2026-10-04", "archived": False}
        args = ["old/tools", "--domain", "writing", "--kind", "skill", "--path", "/skills/Edit/"]
        status, out, err = self.command(new_entry, *args, replies={"old/tools": live})
        self.assertEqual((status, err), (0, ""))
        (path, entry), = common.load_entries()
        self.assertEqual(path, self.root / "writing" / "Example--Tools--Edit.json")
        self.assertIn(str(path), out)
        self.assertEqual(entry["tier"], "notable")
        self.assertEqual(entry["path"], "skills/Edit")
        self.assertEqual(entry["license"], "none")
        self.assertEqual(entry["evidence"], "none")
        self.assertIn("TODO", entry["verdict"])
        self.assertEqual(entry["summary"].count("é"), 120)
        self.assertEqual(entry["stats"], {"stars": 41, "pushed": "2026-10-04",
                                          "archived": False, "checked": entry["added"]})
        date.fromisoformat(entry["added"])
        self.assertEqual(common.entry_identity(entry), "example/tools#skills/edit")
        self.assertEqual(common.entry_name(entry), "Example/Tools: Edit")
        self.assertEqual(common.entry_url(entry), "https://github.com/Example/Tools/tree/HEAD/skills/Edit")

    def test_failed_add_never_overwrites_a_reviewed_entry(self):
        args = ["a/b", "--domain", "docs", "--kind", "tool"]
        status, _, err = self.command(new_entry, *args, replies={"a/b": None})
        self.assertEqual(status, 1)
        self.assertIn("not found", err)
        self.assertEqual(common.load_entries(), [])
        entry = {"repo": "a/b", "verdict": "Reviewed by Sam."}
        path = self.root / "docs" / common.entry_filename(entry)
        common.write_entry(path, entry)
        live = {"full_name": "a/b", "license": "MIT", "description": "",
                "stars": 2, "pushed": "", "archived": False}
        status, _, err = self.command(new_entry, *args, replies={"a/b": live})
        self.assertEqual(status, 1)
        self.assertIn("already exists", err)
        self.assertEqual(common.load_entries(), [(path, entry)])

    def test_refresh_continues_after_missing_repo_and_reports_changes(self):
        missing = {"repo": "a/missing", "stats": {"stars": 5}}
        moved = {"repo": "b/old", "license": "MIT"}
        web = {"url": "https://example.org/guide", "slug": "guide", "title": "Field guide"}
        for entry in [missing, moved, web]:
            common.write_entry(self.root / "docs" / common.entry_filename(entry), entry)
        live = {"full_name": "b/new", "license": "ISC", "stars": 8,
                "pushed": "2026-01-02", "archived": True}
        status, notes, err = self.command(refresh_stats, replies={"a/missing": None, "b/old": live})
        self.assertEqual((status, err), (1, ""))
        notes = " ".join(notes.split())
        for note in ["GONE a/missing", "MOVED b/old -> b/new", "ARCHIVED b/old",
                     "LICENSE b/old: listed MIT, GitHub reports ISC"]:
            self.assertIn(note, notes)
        rows = {path.name: data for path, data in common.load_entries()}
        self.assertEqual(rows["a--missing.json"], missing)
        self.assertEqual(rows["web--guide.json"], web)
        updated = rows["b--old.json"]
        self.assertEqual(updated["repo"], "b/old")
        self.assertEqual(updated["license"], "ISC")
        self.assertEqual(updated["stats"]["stars"], 8)
        self.assertTrue(updated["stats"]["archived"])
        self.assertEqual(updated["stats"]["pushed"], live["pushed"])

        # A targeted refresh ignores the missing repo and does not repeat the archive notice.
        live.update(full_name="B/Old", stars=9)
        status, notes, err = self.command(refresh_stats, "B/OLD", replies={"b/old": live})
        self.assertEqual((status, notes.strip(), err), (0, "no changes that need a maintainer", ""))
        self.assertEqual(json.loads((self.root / "docs/b--old.json").read_text())["stats"]["stars"], 9)

    def test_missing_license_replaces_only_an_unclassified_value(self):
        entry = {"license": "custom"}
        note = refresh_stats.check_license("a/b", entry, None)
        self.assertEqual(entry["license"], "none")
        self.assertIn('"github_license": "none"', note)


class FalsePositiveReports(CommandCase):
    def test_html_retains_structure_and_strips_navigation_and_code(self):
        html = ('<header>Menu</header><div class="navfooter">Next</div><h2>Tea &amp; coffee</h2>'
                '<script>ignored</script><li>Tea<br>Green</li><pre>code</pre>'
                '<tr><th>Price</th><td>12</td></tr>')
        lines = [line for line in false_positives.html_to_text(html).splitlines() if line]
        self.assertEqual(lines, ["## Tea & coffee", "- Tea", "Green", "| Price | 12"])

    def report(self, *args):
        status, out, err = self.invoke(false_positives, *args)
        self.assertEqual((status, err), (0, ""))
        return out

    def test_prose_counts_every_match_but_limits_examples(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            phrase = "a lasting impact"
            (root / "a.html").write_text(f"<nav>{phrase}</nav><p>{phrase}. {phrase}.</p>")
            for name in ["b.md", "ignore.md", "other.txt", ".git/index.md"]:
                path = root / name
                path.parent.mkdir(exist_ok=True)
                path.write_text(phrase)
            data = json.loads(self.report(
                folder, "--domain", "writing", "--json", "--examples", "1",
                "--suffix", ".html", "--suffix", ".md", "--exclude", "*ignore.md",
            ))
            self.assertEqual((data["files"], data["size"], data["unit"]), (2, 9, "words"))
            rule = data["rules"]["W002"]
            self.assertEqual((rule["hits"], rule["files"], rule["rate"]), (3, 2, 333.333))
            self.assertEqual(rule["examples"], [f"{root / 'a.html'}: lasting impact"])

    def test_code_ignores_blank_lines_and_skips_whole_minified_files(self):
        with tempfile.TemporaryDirectory() as folder:
            code = Path(folder) / "script.py"
            other = Path(folder) / "other.py"
            bundle = Path(folder) / "bundle.js"
            code.write_text("# Initialize the counter\n\nx = 0\n")
            other.write_text("# Initialize the clock\nt = 0\n")
            bundle.write_text("// Initialize the counter\n" + "x" * (false_positives.MINIFIED_LINE + 1))
            report = self.report(str(code), str(other), str(bundle), "--domain", "code")
            self.assertIn("2 files, 4 lines", report)
            self.assertIn("1 minified file", report)
            self.assertIn("2 hits in 2 files, 50.0 per 100 (allowance 1)", report)
            self.assertIn(f"{code}: # Initialize", report)
            self.assertNotIn(str(bundle), report)
            self.assertIn("C002", report.split("no hits: ")[1].split())
