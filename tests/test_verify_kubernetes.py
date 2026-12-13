# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review literal Deployment selectors without parsing templates or running a cluster."""
import json
import unittest

from scorer import pr_comment, verify, verify_config

DEPLOYMENT = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: private-shop
  labels:
    app: unrelated
spec:
  replicas: 2
  selector:
    matchLabels:
      app: queue
  template:
    metadata:
      labels:
        app: worker
    spec:
      containers:
        - name: private-shop
          image: example.org/private-shop:1
"""
GOOD = DEPLOYMENT.replace("app: worker", "app: queue")
RULE = "kubernetes-selector-mismatch"


class DeploymentSelectors(unittest.TestCase):
    def review(self, text, suffix=".yaml"):
        item = verify.review_bytes("deploy" + suffix, text.encode())
        self.assertEqual((item["tool"], item["level"]), ("yaml-basic", "text"))
        self.assertNotIn("private", json.dumps(item))
        return item

    def test_explicit_mismatch_links_to_the_pod_label_and_explains_the_selector(self):
        for suffix in (".yaml", ".YML"):
            item = self.review(DEPLOYMENT, suffix)
            self.assertEqual(item["status"], "findings")
            issue, = item["findings"]
            self.assertEqual((issue["rule"], issue["line"], issue["column"]), (RULE, 15, 9))
            self.assertIn("matchLabels", issue["problem"])
            self.assertIn("line 11", issue["problem"])
            self.assertIn("template", issue["fix"])
            for word in ("queue", "worker"):
                self.assertNotIn(word, json.dumps(issue))
            data = dict(files=[item], sha="b" * 40, removed=0, unscanned=0)
            self.assertTrue(pr_comment.needs_review(data))
            body = pr_comment.render(data, 7, "example/shop")
            self.assertIn(f"/deploy{suffix}#L15", body)
            self.assertIn("Basic text checks", body)

    def test_extra_labels_are_allowed_and_a_second_conflict_survives_quotes_and_comments(self):
        first = GOOD.replace("app: queue", "app: 'queue'", 1)
        second = first.replace("      app: 'queue'", "      app: 'queue'\n      shop.io/tier: web")
        extra = second.replace("        app: queue", '        shop.io/tier: "web"\n        app: queue')
        for control in (GOOD, first, extra, GOOD.replace("        app: queue", "        app: queue\n        env: prod")):
            self.assertEqual(self.review(control)["findings"], [])
        broken = "---\n# example\n" + extra.replace('"web"', '"api" # renamed')
        issue, = self.review(broken.replace("\n", "\r\n"))["findings"]
        self.assertEqual((issue["rule"], issue["line"]), (RULE, 18))
        self.assertIn("line 14", issue["problem"])

    def test_missing_selector_key_only_in_a_complete_pod_label_map(self):
        wrong_key = DEPLOYMENT.replace("app: worker", "component: worker").replace("app: unrelated", "app: queue")
        additional = GOOD.replace("      app: queue\n  template:",
                                  "      app: queue\n      shop.io/tier: web\n  template:")
        additional = additional.replace("        app: queue", "        app: queue\n        zone: west")
        for text, line, labels in ((wrong_key, 11, 14), (additional, 12, 15)):
            with self.subTest(line=line):
                item = self.review(text)
                self.assertEqual(item["status"], "findings")
                issue, = item["findings"]
                self.assertEqual((issue["rule"], issue["line"], issue["column"]), (RULE, line, 7))
                self.assertIn("missing", issue["problem"])
                self.assertIn(f"line {labels}", issue["problem"])
                self.assertNotIn("shop.io", json.dumps(issue))
        fixed = additional.replace("        zone: west", "        zone: west\n        shop.io/tier: web")
        self.assertEqual(self.review(fixed)["findings"], [])
        self.assertEqual(self.review(wrong_key.replace("component: worker", "app: queue"))["findings"], [])
        conflict = additional.replace("        app: queue", "        shop.io/tier: api")
        issue, = self.review(conflict)["findings"]
        self.assertIn("conflicts", issue["problem"])
        self.assertIn("line 12", issue["problem"])
        self.assertIn("Restore the selector", issue["fix"])

    def test_ambiguous_label_keys_and_absent_maps_do_not_prove_a_missing_requirement(self):
        for key in ("App", "'app'", "yes", "1", "01", "a/b/c", "bad..prefix/test", "Upper.io/app",
                    "a" * 64, "a" * 254 + "/tier", "invalid-", "shop.io/"):
            with self.subTest(key=key):
                self.assertEqual(self.review(DEPLOYMENT.replace("app: worker", f"{key}: worker"))["findings"], [])
        for unknown in ("name: worker", "labels:", "labels: {}", "labels: *shared", "labels: {app: queue}",
                        "labels:\n        tier: web\n        <<: *default", "labels:\n        zone: null"):
            with self.subTest(unknown=unknown):
                self.assertEqual(self.review(DEPLOYMENT.replace("labels:\n        app: worker", unknown))["findings"], [])
        for key in ("shop//tier", "shop./tier", "bad_", "team/123."):
            self.assertEqual(self.review(DEPLOYMENT.replace("app: queue", f"{key}: queue"))["findings"], [])

    def test_one_literal_container_port_with_or_without_list_indentation(self):
        for spaces in (6, 8):
            indent = " " * spaces
            with self.subTest(indent=spaces):
                source = DEPLOYMENT.split("        - name:")[0] + (
                    f"{indent}- name: shop\n{indent}  image: example.org/shop:1\n"
                    f"{indent}  ports:\n{indent}  - containerPort: 8080\n")
                self.assertEqual(self.review(source.replace("worker", "queue"))["findings"], [])
                self.assertEqual([i["rule"] for i in self.review(source)["findings"]], [RULE])
                more = source + f"{indent}- name: sidecar\n{indent}  image: other:1\n"
                self.assertEqual(self.review(more)["findings"], [])

    def test_abstain_on_ambiguous_yaml_or_insufficient_evidence(self):
        changes = [
            ("apps/v1", "apps/v1beta1"), ("Deployment", "StatefulSet"),
            ("metadata:\n  name: private-shop", "metadata:"),
            ("      containers:", "      initContainers:"), ("- name:", "  name:"),
            ("          image: example.org/private-shop:1", ""),
            ("      app: queue", "      app: queue\n      app: worker"),
            ("  selector:", "  Selector:\n    matchLabels:\n      app: worker\n  selector:"),
            ("      app: queue", "      app: 'queue"), ("app: queue", "app: *value"),
            ("app: queue", "app: &value queue"), ("app: queue", "app: !!str queue"),
            ("app: queue", "app: {{ .Values.name }}"), ("private-shop:1", "${IMAGE}"),
            ("app: queue", "app: >\n        queue"), ("app: queue", "app: |\n        queue"),
            ("app: queue", "app: yes"), ("app: queue", "app: 0123"), ("app: worker", "app: null"),
            ("app: worker", "app: worker#comment"), ("app: worker", "app: worker # {{ end }}"),
            ("app: queue", "app: queue\n      yes: queue"), ("app: worker", "app: worker\r# next"),
            ("app: worker", "app: worker\n        other:"), ("  replicas: 2", "  replicas:"),
            ("app: worker", "app: worker\n        <<: *default"), ("app: worker", "component: &name worker"),
            ("app: worker", "app: worker\n          env: prod"), ("app: worker", "app:\n          k: worker"),
            ("matchLabels:\n      app: queue", "matchLabels: {app: queue}"),
            ("        app: worker", "       app: worker\n        extra: other"),
            ("  selector:", "  selector:\n    matchExpressions:\n      - key: region"),
            ("  template:", "  template:\n    metadata:\n      labels:\n        app: queue\n  template:"),
        ]
        for old, new in changes:
            with self.subTest(change=new):
                self.assertIn(old, DEPLOYMENT)
                self.assertEqual(self.review(DEPLOYMENT.replace(old, new))["findings"], [])
        for text in (DEPLOYMENT + "---\n" + GOOD, "  " + DEPLOYMENT, "name: example\n---\n" + DEPLOYMENT,
                     "script: |\n" + "  " + DEPLOYMENT.replace("\n", "\n  "), DEPLOYMENT + "# x\n" * 5000,
                     DEPLOYMENT + "#" + "x" * (128 * 1024)):
            self.assertEqual(self.review(text)["findings"], [])
        self.assertEqual(self.review(DEPLOYMENT, ".cff")["findings"], [])

    def test_existing_layout_errors_still_block(self):
        for text, rule in (("\tbad: private", "yaml-tab-indent"), ("key: bad: private", "yaml-extra-colon")):
            _, issues = verify_config.inspect_config(DEPLOYMENT + text, ".yml")
            self.assertEqual([i["rule"] for i in issues], [rule])
