# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check one literal Deployment. Abstain outside a small subset of block YAML.

The deployment API requires the selector to match the Pod template. Extra
labels are valid. A matchLabels entry requires equality for that key.
https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#selector
https://docs.redhat.com/en/documentation/openshift_container_platform/4.15/html/workloads_apis/deployment-apps-v1
https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/#resources-that-support-set-based-requirements
"""
import re

_SELECTOR = ("spec", "selector", "matchLabels")
_LABELS = ("spec", "template", "metadata", "labels")
_CONTAINERS = ("spec", "template", "spec", "containers")
_LISTS = {_CONTAINERS, _CONTAINERS + ("ports",)}
_FIELD = re.compile(r"""([a-zA-Z0-9][a-zA-Z0-9_./-]*):(?: +(["']?)([a-zA-Z0-9][a-zA-Z0-9_./:@-]*)\2)?""")
_LABEL = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9_.-]{0,61}[a-zA-Z0-9])?")
_DNS = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_IMPLICIT = {"y", "n", "yes", "no", "true", "false", "on", "off", "null"}


def _literal_key(key):
    """Stay within unambiguous plain keys and the Kubernetes qualified name syntax."""
    prefix, _, name = key.rpartition("/")
    if key.lower() in _IMPLICIT or key[0].isdigit() or not _LABEL.fullmatch(name):
        return False
    return not prefix or (len(prefix) <= 253 and all(_DNS.fullmatch(part) for part in prefix.split(".")))


def _fields(source):
    """Read plain keys and one-line values. Allow one container and one optional port."""
    fields = {}
    seen = set()
    lists = set()
    stack = [(-1, ())]
    indents = {(): 0}
    started = False
    for number, line in enumerate(source.split("\n"), 1):
        content, comment, _ = line.partition("#")
        if comment and content and not content.endswith(" "):
            return {}
        content = content.rstrip(" ")
        if not content:
            continue
        if not started and content == "---":
            started = True
            continue
        started = True
        text = content.lstrip(" ")
        entry = text.startswith("- ")
        if entry:
            text = text[2:]
        indent = len(content) - len(text)
        while stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if entry:
            if parent in lists or parent not in _LISTS or indent - 2 < stack[-1][0]:
                return {}
            lists.add(parent)
        if parent in _LISTS and parent not in lists:
            return {}
        field = _FIELD.fullmatch(text)
        if not field or indents.setdefault(parent, indent) != indent or len(stack) > 16:
            return {}
        key, quote, value = field.groups()
        path = parent + (key,)
        # A decoder can fold case on struct fields. Never guess which key wins.
        identity = parent + (key.lower(),)
        if identity in seen:
            return {}
        seen.add(identity)
        if parent in (_SELECTOR, _LABELS):
            if not _literal_key(key) or not value or not _LABEL.fullmatch(value):
                return {}
            if not quote and (value[0].isdigit() or value.lower() in _IMPLICIT):
                return {}
        fields[path] = value, number, indent + 1
        if value is None:
            stack.append((indent, path))
    if any(not value and path not in indents for path, (value, _, _) in fields.items()):
        return {}
    return fields


def conflict(source):
    """Locate a proven conflict and explain the other side without echoing labels."""
    if len(source) > 128 * 1024 or source.count("\n") > 2048 or "matchLabels" not in source:
        return None
    source = source.replace("\r\n", "\n")
    if any(token in source for token in ("\r", "\u0085", "\u2028", "\u2029", "{{", "{%", "${", "<%")):
        return None
    fields = _fields(source)
    if (fields.get(("apiVersion",), (None,))[0] != "apps/v1"
            or fields.get(("kind",), (None,))[0] != "Deployment"):
        return None
    for required in (("metadata", "name"), _CONTAINERS + ("name",), _CONTAINERS + ("image",)):
        if required not in fields or not fields[required][0]:
            return None
    # An omitted or opaque map cannot prove absence. A case-only difference
    # is also outside this check. Prefer a direct conflict when both exist.
    labels = {path[-1].lower() for path in fields if path[:-1] == _LABELS}
    if not labels:
        return None
    missing = None
    for path, (expected, number, column) in fields.items():
        if path[:-1] == _SELECTOR:
            actual = fields.get(_LABELS + (path[-1],))
            if actual and actual[0] != expected:
                return actual[1], actual[2], f"This Pod label conflicts with matchLabels on line {number}."
            if not missing and path[-1].lower() not in labels:
                missing = (number, column,
                           f"This matchLabels key is missing from the Pod template labels on line {fields[_LABELS][1]}.")
    return missing
