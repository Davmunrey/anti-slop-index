# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review estimator validation without importing NumPy or scikit-learn."""
import unittest

from scorer import pr_bot, pr_comment
from test_verify_edges import scan


MODEL = """import numpy as np
from sklearn.utils.validation import validate_data

class Segmenter:
    def fit_predict(self, rows):
        rows = validate_data(self, rows, dtype=[np.float64, np.float32])
        return self._group(rows)

    def predict(self, rows):
        rows = validate_data(self, rows, reset=False)
        return np.argmax(self._scores(rows), axis=1)
"""


class DtypeAdvice(unittest.TestCase):
    def test_integer_prediction_comparison_is_nonblocking(self):
        report = scan(MODEL)
        item, = report["files"]
        self.assertEqual([(i["rule"], i["line"]) for i in item.get("advice", [])], [("PY-DTYPE001", 10)])
        self.assertFalse(pr_comment.needs_review(report))
        for output in (pr_comment.render(report, 8), "\n".join(pr_bot._summary_rows(report))):
            for part in ("PY-DTYPE001", "example.py#L10", "integer", "float"):
                self.assertIn(part, output)
            self.assertNotIn("_scores", output)

    def test_aliased_validator_and_transform_pair(self):
        source = MODEL.replace("predict", "transform").replace("validate_data(", "check(")
        source = source.replace("import validate_data", "import validate_data as check")
        source = source.replace("[np.float64, np.float32]", "np.float64")
        source = source.replace("np.argmax(self._scores(rows), axis=1)", "self._map(rows)")
        self.assertEqual([i["rule"] for i in scan(source)["files"][0].get("advice", [])], ["PY-DTYPE001"])

    def test_namespace_lookup_and_training_decorator(self):
        source = MODEL.replace("import numpy as np", "from sklearn.utils._array_api import get_namespace\n"
                                                   "from sklearn.base import _fit_context")
        source = source.replace("    def fit_predict", "    @_fit_context()\n    def fit_predict")
        source = source.replace("rows = validate_data", "np, _ = get_namespace(rows)\n        rows = validate_data")
        self.assertEqual([i["rule"] for i in scan(source)["files"][0].get("advice", [])], ["PY-DTYPE001"])

    def test_float_attributes_need_a_known_unshadowed_namespace(self):
        fake = MODEL.replace("import numpy as np", "class Types:\n    float64 = int")
        fake = fake.replace("[np.float64, np.float32]", "Types.float64")
        fake = fake.replace("np.argmax(self._scores(rows), axis=1)", "self._scores(rows)")
        for source in (
            fake,
            MODEL.replace("import numpy as np", "import custom as np"),
            MODEL.replace("import numpy as np", "from custom import numpy as np"),
            MODEL.replace("fit_predict(self, rows)", "fit_predict(self, rows, np)"),
            MODEL.replace("import numpy as np", "import numpy as np\nnp = other"),
            MODEL.replace("np.float32", "custom.float32"),
            MODEL.replace("import numpy as np", "import numpy as np\nfrom custom import *"),
        ):
            with self.subTest(source=source):
                self.assertNotIn("advice", scan(source)["files"][0])
        for alias in ("numpy", "numeric"):
            source = MODEL.replace("import numpy as np", "import numpy" + (" as numeric" if alias == "numeric" else ""))
            source = source.replace("np.", alias + ".")
            self.assertEqual([i["rule"] for i in scan(source)["files"][0]["advice"]], ["PY-DTYPE001"])

    def test_namespace_must_come_from_the_validated_data(self):
        source = MODEL.replace("import numpy as np", "from sklearn.utils._array_api import get_namespace as ns")
        source = source.replace("rows = validate_data", "np, _ = ns(rows)\n        rows = validate_data")
        self.assertEqual([i["rule"] for i in scan(source)["files"][0]["advice"]], ["PY-DTYPE001"])
        for old, new in (
                ("sklearn.utils._array_api", ".sklearn.utils._array_api"),
                ("sklearn.utils._array_api", "other"),
                ("fit_predict(self, rows)", "fit_predict(self, rows, ns)"),
                ("np, _ = ns(rows)", "_, np = ns(rows)"),
                ("ns(rows)", "ns(other)"),
                ("ns(rows)", "ns(rows, xp=other)"),
                ("np, _ = ns(rows)", "np, _ = ns(rows)\n        np = other"),
                ("np, _ = ns(rows)", "np = ns(rows)")):
            with self.subTest(new=new):
                self.assertNotIn("advice", scan(source.replace(old, new))["files"][0])
        self.assertNotIn("advice", scan(MODEL.replace("    def fit_predict",
                                                       "    @_fit_context()\n    def fit_predict"))["files"][0])

    def test_matching_dtypes_and_uncertain_inputs_are_quiet(self):
        for source in (
            MODEL.replace("reset=False", "reset=False, dtype=[np.float64, np.float32]"),
            MODEL.replace("[np.float64, np.float32]", "[np.float32, np.int32]"),
            MODEL.replace("reset=False", "reset=False, **options"),
            MODEL.replace("reset=False", "skip_check_array=True, reset=False"),
            MODEL.replace("reset=False", "reset=True"),
            MODEL.replace("reset=False", "reset=False, dtype=float"),
            MODEL.replace("validate_data(self, rows, reset=False)", "preprocess(rows)"),
            MODEL.replace("    def predict", "    def predict(self): return None\n    def predict"),
            MODEL.replace("    def predict(self, rows):", "    def predict(self, rows):\n        if rows is None: return"),
            MODEL.replace("def predict(self, rows)", "def predict(model, rows)"),
            MODEL.replace("np.argmax(self._scores(rows), axis=1)", "rows"),
            MODEL.replace("sklearn.utils.validation", "other"),
            MODEL.replace("def predict(self, rows)", "def predict(self, rows, validate_data)"),
            MODEL.replace("def fit_predict", "def fit_transform"),
            MODEL.replace("    def fit_predict", "    @staticmethod\n    def fit_predict"),
            MODEL.split("    def predict")[0] + "    def predict(self, rows):\n        rows, _ = rows.shape",
            MODEL.replace("    def predict", "class Other:\n    def predict"),
            MODEL.replace("    def predict", "    @staticmethod\n    def predict"),
            MODEL.replace("rows = validate_data", "rows = rows.astype(float)\n        rows = validate_data"),
            MODEL.replace("self._scores(rows)", "self._scores(rows.astype(float))"),
            MODEL.replace("        return np.argmax", "        rows = rows.astype(float)\n        return np.argmax"),
        ):
            with self.subTest(source=source):
                self.assertNotIn("advice", scan(source)["files"][0])
