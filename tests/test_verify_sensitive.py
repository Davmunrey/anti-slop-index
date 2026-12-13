# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Only synthetic, repeated character patterns. No external files or provider calls."""
import json
import unittest

from scorer.verify_sensitive import inspect_sensitive


def pattern(length):
    alphabet = "".join(letter + str(i) for i, letter in enumerate("AbCdEfGh"))
    return (alphabet * 16)[:length]


class Sensitive(unittest.TestCase):
    def warning(self, source, rule, line, column):
        result, = inspect_sensitive(source)
        self.assertEqual(set(result), {"rule", "name", "problem", "fix", "line", "column", "reference"})
        self.assertEqual((result["rule"], result["line"], result["column"]), (rule, line, column))
        self.assertIsNone(result["reference"])
        self.assertIn("rotate", result["fix"])
        self.assertNotIn(pattern(8), json.dumps(result))
        return result

    def test_private_headers_require_plausible_following_material(self):
        for kind in ("", "RSA ", "EC ", "DSA ", "ENCRYPTED ", "OPENSSH "):
            label = kind + "PRIVATE KEY"
            header = "-----BEGIN " + label + "-----"
            for separator in ("\\n", "\r\n", "\n"):
                body = header + separator + pattern(60) + separator + "-----END " + label + "-----"
                self.warning("first\r  " + body, "SECRET001", 2, 3)
            for tail in ("", "Documentation", "X" * 64, "REDACTED" + pattern(56)):
                self.assertEqual(inspect_sensitive(header + "\n" + tail), [])
        self.assertEqual(inspect_sensitive("-----BEGIN PUBLIC KEY-----\n" + pattern(64)), [])

    def test_provider_markers_are_redacted_and_override_assignment_warning(self):
        prefixes = [("gh" + kind + "_", 36) for kind in "pousr"]
        prefixes += [("github_" + "pat_", 82), ("xox" + "b-" + ("1" * 10 + "-") * 2, 24),
                     ("sk_" + "live_", 24), ("rk_" + "live_", 24),
                     ("sk-" + "proj-", 96), ("sk-" + "svcacct-", 88), ("sk-", 48)]
        for prefix, length in prefixes:
            with self.subTest(prefix=prefix):
                synthetic = prefix + pattern(length)
                location = 'π {"api_key":"'
                result = self.warning(location + synthetic + '"}', "SECRET002", 1, len(location) + 1)
                self.assertNotIn(prefix, json.dumps(result))
                self.assertEqual(inspect_sensitive("suffix" + synthetic), [])
                self.assertEqual(inspect_sensitive(prefix + "0" * length), [])
                self.assertEqual(inspect_sensitive(prefix + "REDACTED" + pattern(length - 8)), [])

    def test_sensitive_assignments_in_varied_formats(self):
        for prefix, ending in (('export DB_PASSWORD="', '"'), ("client-secret: '", "'"),
                               ('{"access_token": "', '"}'), ('API_KEY=', ''), ('passwd = "', '" # config'),
                               ('const apiKey = "', '";'), ("'passphrase': '", "',")):
            with self.subTest(prefix=prefix):
                self.warning("\n\r\n" + prefix + pattern(18) + ending, "SECRET003", 3, len(prefix) + 1)
        self.warning("secret: " + "".join(format(i, "x") for i in range(16)) * 2, "SECRET003", 1, 9)

    def test_placeholders_variables_and_public_identifiers_are_ignored(self):
        for marker in ("EXAMPLE", "Sample", "placeholder", "REDACTED", "Dummy", "change-me",
                       "REPLACE_ME", "Your_", "FAKE_", "test_", "demo-", "mock-", "XXXXX", "***"):
            self.assertEqual(inspect_sensitive('password="' + marker + pattern(16) + '"'), [])
        for source in (
                "api_key=$SERVICE_TOKEN", "password=$" + "{A_PLACEHOLDER}",
                "password=process.env.DB_Credential123456", "api_key=env.API_KEY",
                'token = os.getenv("ACCESS_TOKEN")', "password=" + "a" * 48,
                "password=onlyalphabetical", "password=123456789012345", "token=aBc1",
                "password=https://hostname.invalid/First123456", "field=" + pattern(28),
                "password=storage.serviceCredential234", "const apiKey = currentKeyFromStore123;",
                "password_hint=" + pattern(32), "publicKey=" + pattern(32),
                "sk_" + "test_" + pattern(32), "gh" + "p_" + pattern(37)):
            self.assertEqual(inspect_sensitive(source), [])

    def test_order_and_output_limit_apply_across_detectors(self):
        header = "-----BEGIN " + "PRIVATE KEY-----\n"
        source = "password=" + pattern(20) + "\n"
        source += "gh" + "p_" + pattern(36) + "\n" + header + pattern(64) + "\n"
        results = inspect_sensitive(source * 40)
        self.assertEqual(len(results), 32)
        self.assertEqual([x["line"] for x in results[:6]], [1, 2, 3, 5, 6, 7])
        self.assertEqual([x["rule"] for x in results[:3]], ["SECRET003", "SECRET002", "SECRET001"])
        self.assertNotIn(pattern(8), json.dumps(results))
        self.warning("z" * 250000 + "\nsecret=" + pattern(15), "SECRET003", 2, 8)
