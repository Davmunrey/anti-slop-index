# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise emitted tests only against hand-written fixtures in temporary directories."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

from scorer import business, generate_tests


def case(filename="shop/price.py", **kwargs):
    return {"file": filename, "function": "total", "args": [5000], "expected": 5000, **kwargs}


class GeneratedTests(unittest.TestCase):
    def setUp(self):
        old = Path.cwd()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, old)
        os.chdir(temp.name)
        Path("shop").mkdir()
        self.target = Path("shop/price.py")
        self.target.write_text("raise RuntimeError('never import during generation')\n", encoding="utf-8")
        self.manifest = Path(business.MANIFEST)
        self.write(case())

    def write(self, *cases):
        self.manifest.write_text(json.dumps({"version": 1, "cases": cases}), encoding="utf-8")

    def cli(self, *args, status=0):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(generate_tests.main(list(args)), status, err.getvalue())
        if status:
            self.assertEqual(out.getvalue(), "")
            self.assertEqual(err.getvalue(),
                             "Cannot generate tests. Check the manifest, exact target path and file types.\n")
        else:
            self.assertEqual(err.getvalue(), "")
        return out.getvalue()

    def test_selects_one_file_by_exact_path_without_loading_source(self):
        self.write(case("private.js", function="private", args=[917281]), case(), case(args=[100], expected=499))
        self.manifest.rename("policy.json")
        with patch("subprocess.Popen", side_effect=AssertionError), \
                patch("socket.socket", side_effect=AssertionError), \
                patch.object(Path, "open", side_effect=AssertionError), \
                patch.object(generate_tests.web, "existing_file", wraps=generate_tests.web.existing_file) as opened:
            output = self.cli("shop/price.py", "--contracts", "policy.json")
        opened.assert_called_once()
        self.assertEqual(opened.call_args.args[0], Path("policy.json"))
        self.assertEqual(output, self.cli("shop/price.py", "--contracts", "policy.json"))
        self.assertIn("test_case_02", output)
        self.assertIn("test_case_03", output)
        for hidden in ("test_case_01", "private", "917281", "never import"):
            self.assertNotIn(hidden, output)
        self.assertEqual(set(os.listdir()), {"policy.json", "shop"})

    def run_suite(self, count):
        # Only run suites from the fixed local examples below, never a project contract.
        Path("test_checkout.py").write_text(self.cli("shop/price.py"), encoding="utf-8")
        cls = run_path("test_checkout.py")["ContractTests"]
        results = unittest.TestResult()
        unittest.defaultTestLoader.loadTestsFromTestCase(cls).run(results)
        self.assertEqual(results.errors, [])
        self.assertEqual(results.testsRun, count)
        return [test.id().rsplit(".", 1)[-1] for test, _ in results.failures]

    def test_python_suite_runs_reports_original_numbers_and_distinguishes_booleans(self):
        self.write(case(kwargs={"discount": 5}, expected=4995),
                   case(function="free", expected=True), case(function="items", args=[], expected=[1, 2]))
        source = ("def total(n, *, discount): return n - discount\n"
                  "def free(n): return n >= 5000\n"
                  "def items(): return [1, 2]\n")
        self.target.write_text(source, encoding="utf-8")
        self.assertEqual(self.run_suite(3), [])
        self.target.write_text("def total(n, *, discount): return n + discount\n"
                               "def free(n): return 1\ndef items(): return [True, 2]\n", encoding="utf-8")
        self.assertEqual(self.run_suite(3), ["test_case_01", "test_case_02", "test_case_03"])

    def test_number_cannot_pass_as_a_boolean_or_vice_versa(self):
        self.write(case(args=[True], expected=1), case(args=[False], expected=0))
        self.target.write_text("def total(n): return n\n", encoding="utf-8")
        self.assertEqual(self.run_suite(2), ["test_case_01", "test_case_02"])

    def test_keyword_arguments_keep_the_manifest_order(self):
        self.target.write_text("def total(**values): return list(values.values())\n", encoding="utf-8")
        for expected, failures in (([5000, 10], []), ([10, 5000], ["test_case_01"])):
            self.write(case(args=[], kwargs={"subtotal": 5000, "discount": 10}, expected=expected))
            self.assertEqual(self.run_suite(1), failures)

    def test_invoice_uses_the_project_root_only_when_requested(self):
        self.write(*(case("invoice.py", function="invoice", args=[n], expected=amount)
                     for n, amount in ((4999, 5398), (5000, 5000), (5001, 5001))))
        Path("invoice.py").write_text("from shipping import free\n"
                                      "def invoice(n): return n if free(n) else n + 399\n", encoding="utf-8")
        shipping = Path("shipping.py")
        shipping.write_text("def free(n): return n >= 5000\n", encoding="utf-8")

        def replay(*options):
            suite = Path("suite.py")
            suite.write_text(self.cli("invoice.py", *options), encoding="utf-8")
            cls = run_path(str(suite))["ContractTests"]
            results = unittest.TestResult()
            # Like -I, omit the project root but keep the standard library.
            # Python 3.15 can import zipfile while formatting a missing-module error.
            paths = [entry for entry in sys.path if entry and Path(entry).resolve() != Path.cwd()]
            with patch.dict(sys.modules), patch.object(sys, "path", paths.copy()) as original:
                sys.modules.pop("shipping", None)
                unittest.defaultTestLoader.loadTestsFromTestCase(cls).run(results)
                self.assertIs(sys.path, original)
                self.assertEqual(sys.path, paths)
            return results

        self.assertIn("ModuleNotFoundError", replay().errors[0][1])
        correct = replay("--project-imports")
        self.assertEqual(correct.testsRun, 3)
        self.assertTrue(correct.wasSuccessful())
        shipping.write_text("def free(n): return n > 5000\n", encoding="utf-8")
        broken = replay("--project-imports")
        self.assertEqual(broken.testsRun, 3)
        self.assertEqual(broken.errors, [])
        self.assertEqual([test.id().split(".")[-1] for test, _ in broken.failures], ["test_case_02"])
        shipping.unlink()
        self.assertIn("ModuleNotFoundError", replay("--project-imports").errors[0][1])

    def test_javascript_and_typescript_emit_runnable_module_tests(self):
        for ext in ("js", "ts"):
            filename = "shop/prices." + ext
            signature = "n: number" if ext == "ts" else "n"
            source = f"export const total = ({signature}) => n >= 5000;\nexport const zero = () => -0;\n"
            Path(filename).write_text(source, encoding="utf-8")
            self.write(case(filename, expected=True), case(filename, args=[4999], expected=False),
                       case(filename, function="zero", args=[], expected=0))
            output = self.cli(filename)
            self.assertIn(f'import * as subject from "./{filename}";', output)
            self.assertEqual(output.count('test("Contract case '), 3)
            self.assertIn("fn(...[4999])", output)
            self.assertIn(" : actual, false)", output)
            self.cli(filename, "--project-imports", status=2)

    def test_unsafe_paths_and_manifest_fields_cannot_become_code(self):
        for name in ("", "file.ts#x", "z.js?x.js", "test/../other.js", "a//b.js", "/x.py", "C:/file.py",
                     "a\\b.py", "x/%2e%2e/y.js", ".git/config.py", "a/.git/x.py", "a./x.py",
                     "x\nprint(0).py", 'x";private();//.js', "x/" + "a" * 512 + ".ts"):
            with self.subTest(name=name):
                self.cli(name, status=2)
        for invalid in (case(function="total()"), case(args=["private"]), case(expected="private"),
                        case(kwargs={"n')": 1}), case("other.py")):
            self.write(invalid)
            self.cli("shop/price.py", status=2)
        self.manifest.write_bytes(b" " * (business.LIMIT + 1))
        self.cli("shop/price.py", status=2)

    def test_regular_local_files_only(self):
        self.cli("shop/price.py", "--contracts", "shop", status=2)
        self.cli("shop/price.py", "--contracts", "missing.json", status=2)
        Path("link.json").symlink_to(self.manifest)
        self.cli("shop/price.py", "--contracts", "link.json", status=2)
        Path("alias").symlink_to("shop", target_is_directory=True)
        self.write(case("alias/price.py"))
        self.cli("alias/price.py", status=2)
        self.write(case())
        os.link(self.target, "link.py")
        self.cli("shop/price.py", status=2)
        self.target.unlink()
        self.cli("shop/price.py", status=2)
        self.target.symlink_to("../link.py")
        self.cli("shop/price.py", status=2)
