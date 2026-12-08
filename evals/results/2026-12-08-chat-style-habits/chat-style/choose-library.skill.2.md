Use argparse. It ships with Python, so the tool has no dependency to install, and three subcommands are well within what it handles through `add_subparsers`.

Pick click instead if you expect more subcommands later, want less boilerplate (decorators instead of parser setup), or need built-in features such as prompts, colored output or shell completion. The cost is one added dependency.
