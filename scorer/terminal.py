# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Interactive reports. Leave pipes and machine formats on the original code path."""
from __future__ import annotations

import os
import shutil
import sys
import textwrap

# Default to colors from the user's terminal. Explicit themes use the site's red
# proof marks and blue links on the terminal's own background.
THEMES = {
    "auto": ("31", "34"),
    "light": ("38;2;184;34;22", "38;2;26;68;162"),
    "dark": ("38;2;255;118;104", "38;2;148;187;255"),
    "plain": None,
}


def safe(text: str) -> str:
    """Keep control characters in file names and excerpts from moving the cursor."""
    return "".join(char if char.isprintable() else ascii(char)[1:-1] for char in text)


def for_stdout(theme):
    if (theme == "plain" or not sys.stdout.isatty() or os.environ.get("NO_COLOR")
            or os.environ.get("TERM") == "dumb"):
        return None
    return Report(*THEMES[theme])


class Report:
    def __init__(self, ink, link):
        self.ink = ink
        self.link = link
        self.width = max(28, min(shutil.get_terminal_size().columns - 1, 84))

    @staticmethod
    def mark(code, text):
        return f"\033[{code}m{text}\033[0m"

    def header(self, section):
        return self.mark("1", "Anti-Slop Index") + "  " + self.mark(self.link, section)

    def explain(self, explanation):
        lines = [self.header("Rule reference"), ""]
        for i, line in enumerate(explanation.splitlines()):
            if i == 0:
                line = self.mark("1;" + self.ink, line)
            elif line in ("Matches", "Does not match", "Sources"):
                line = self.mark("1;" + self.link, line)
            lines.append(line)
        return "\n".join(lines)

    def rule(self, rule, domain, weight):
        code = self.mark(self.link, f"{rule['id']:<6}")
        return f"{code} {domain:<12} w={weight:<4} {rule['title']}"

    def review(self, results, top, limit):
        lines = [self.header("Draft review")]
        first = None
        for result in results:
            name = safe(result["file"])
            domain = result["domain"]
            gap = "  " if len(name) + 2 + len(domain) <= self.width else "\n"
            lines += ["", self.mark("1", name) + gap + self.mark(self.link, domain)]
            unit = result["unit"]
            per = "1,000 words" if unit == "words" else "100 lines"
            size = result["size"]
            count = f"{size} {unit[:-1] if size == 1 else unit}"
            if result.get("changed_only"):
                count += " changed"
            score = result["score"]
            rate = f"Score {score} per {per}"
            gap = "  /  " if len(count) + 5 + len(rate) <= self.width else "\n"
            label = count + gap + rate
            if limit is not None:
                status = f"{'Above' if score > limit else 'Within'} limit {limit:g}"
                gap = "  /  " if len(label) + 5 + len(status) <= self.width else "\n"
                label += gap + self.mark(self.ink if score > limit else self.link, status)
            lines.append(label)
            findings, notices = result["findings"], result.get("notices", [])
            if not findings and not notices:
                lines.append("  No matches")
            for item in findings[:top] + notices:
                notice = item in notices
                code = self.mark(self.link if notice else self.ink, item["id"])
                first = first or item["id"]
                suffix = " (not scored)" if notice else ""
                title = f"{item['title']}  x{item['hits']}{suffix}"
                wrapped = textwrap.wrap(title, self.width - len(item["id"]) - 4)
                lines.append("  " + code + "  " + wrapped[0])
                lines.extend(" " * (len(item["id"]) + 4) + part for part in wrapped[1:])
                for sample in item["examples"]:
                    prefix = f"    L{sample['line']}  "
                    lines.extend(textwrap.wrap(safe(sample["text"]), self.width,
                                               initial_indent=prefix, subsequent_indent=" " * len(prefix)))
            if len(findings) > top:
                hidden = len(findings) - top
                message = f"{hidden} more {'rule' if hidden == 1 else 'rules'} matched. Use --top to see more."
                lines.extend(textwrap.wrap(message, self.width, initial_indent="  ", subsequent_indent="  "))
        if first:
            lines += ["", self.mark(self.link, f"slop-score --explain {first}")]
        return "\n".join(lines)
