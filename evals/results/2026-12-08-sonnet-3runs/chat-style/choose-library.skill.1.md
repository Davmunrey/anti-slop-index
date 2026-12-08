Use argparse. For three subcommands it is enough, and it ships with Python, so you add no dependency.

Switch to click if the tool grows to many subcommands, needs prompts or colored output, or you want to test commands with its built-in test runner. Click is cleaner to write, but it is a third-party package that your users must install.

argparse skeleton for three subcommands:

```python
import argparse

parser = argparse.ArgumentParser()
sub = parser.add_subparsers(dest="command", required=True)
sub.add_parser("init")
sub.add_parser("run")
sub.add_parser("clean")
args = parser.parse_args()
```
