# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Flag likely checked-in credentials locally. Only locations and static advice leave this module."""
import re

_LIMIT = 32
# Require plausible material after a PEM header. A header in documentation is
# insufficient. Accept escaped line breaks used in serialized configuration.
_PEM = re.compile(
    r"-----BEGIN (?:RSA |EC |DSA |ENCRYPTED |OPENSSH )?PRIVATE KEY-----"
    r"[ \t]{0,32}(?:\n|\\n)(?P<body>[A-Za-z0-9+/]{32,96})"
)
# Shapes are hints, never claims of validity. Do not send candidates to providers.
_PROVIDER = re.compile(
    r"(?<![A-Za-z0-9_-])(?:"
    r"gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{60,100}|"
    r"xox[baprs]-(?:[0-9]{6,16}-){1,3}[A-Za-z0-9]{16,64}|"
    r"[sr]k_live_[A-Za-z0-9]{24,128}|"
    r"sk-(?:(?:proj|svcacct)-[A-Za-z0-9_-]{40,224}|[A-Za-z0-9]{48})"
    r")(?![A-Za-z0-9_-])"
)
# Recognize bounded literal assignments in code, JSON, YAML and environment files.
_ASSIGNMENT = re.compile(
    r"""(?<![\w-])(["']?)(?:[a-z][a-z0-9_]{0,40}[_-])?"""
    r"(?:password|passwd|passphrase|secret|api[_-]?key|token)\1"
    r"""[ \t]{0,32}[:=][ \t]{0,32}(["'\x60]?)"""
    r"(?P<body>[a-z0-9_+./%!=*^@#:~$&?-]{12,192})\2(?=$|[\s,;)\]}])",
    re.ASCII | re.IGNORECASE,
)
_EXAMPLE = re.compile(
    r"example|sample|placeholder|redacted|dummy|change[_-]?me|replace[_-]?me|"
    r"your[_-]|fake[_-]|mock[_-]|test[_-]|demo[_-]|x{5}|0{8}|\*{3}|"
    r"\$[a-z_]|(?:^|\.)(?:env|environ|secrets|config)\.|^https?://",
    re.IGNORECASE,
)
_ADVICE = {
    "SECRET001": ("private-key-material", "This looks like private key material."),
    "SECRET002": ("provider-credential", "This value resembles a provider credential."),
    "SECRET003": ("literal-credential", "A sensitive setting appears to contain a literal credential."),
}
_FIX = "If genuine, revoke or rotate the credential. Remove it from source and use a secret store."


def _plausible(value):
    if _EXAMPLE.search(value) or len(set(value)) < 8:
        return False
    # Long hexadecimal literals are common in secret stores. For shorter
    # assignments, require a mixture of character classes to avoid prose.
    if len(value) >= 24 and re.fullmatch(r"[a-fA-F0-9]+", value):
        return True
    return (any(c.isdigit() for c in value) and any(c.islower() for c in value)
            and (any(c.isupper() for c in value) or not value.isalnum()))


def inspect_sensitive(source: str) -> list:
    """Return at most 32 redacted warnings in source order. Never retain excerpts."""
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    locations = {}
    for pattern, rule in ((_PEM, "SECRET001"), (_PROVIDER, "SECRET002"), (_ASSIGNMENT, "SECRET003")):
        found = 0
        for match in pattern.finditer(source):
            pos = match.start()
            if pattern is _PEM:
                if not _plausible(match["body"]):
                    continue
            elif pattern is _PROVIDER:
                # Check the final component so the provider prefix alone cannot
                # make a repeated or masked example appear convincing.
                value = match[0]
                if not _plausible(value) or len(set(value[-16:])) < 6:
                    continue
            else:
                pos = match.start("body")
                value = match["body"]
                if not _plausible(value):
                    continue
                # Bare names in source code are commonly variables. Retain
                # compact environment assignments and unquoted YAML values.
                if not match[2] and value.replace(".", "_").isidentifier():
                    head = source[match.start():pos]
                    if "." in value or " =" in head or "= " in head:
                        continue
            locations.setdefault(pos, rule)
            found += 1
            if found == _LIMIT:
                break

    results = []
    previous, line = 0, 1
    for pos in sorted(locations)[:_LIMIT]:
        line += source.count("\n", previous, pos)
        previous = pos
        rule = locations[pos]
        name, problem = _ADVICE[rule]
        results.append(dict(rule=rule, name=name, line=line, column=pos - source.rfind("\n", 0, pos),
                            problem=problem, fix=_FIX, reference=None))
    return results
