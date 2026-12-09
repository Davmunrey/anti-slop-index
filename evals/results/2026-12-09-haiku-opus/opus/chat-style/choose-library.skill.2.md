Argparse, unless the tool already has third-party dependencies or you expect it to grow.

Three subcommands is well within what argparse handles cleanly with `add_subparsers()` and `set_defaults(func=...)`. It ships with Python, so users install nothing extra and a new click release can never break your tool.

Click is the better choice when:
- the tool is installed with pip and already has other dependencies, so one more costs little;
- you expect nested command groups, prompts or many shared options, where its decorators save real boilerplate;
- you want to test commands in-process with its `CliRunner`.
