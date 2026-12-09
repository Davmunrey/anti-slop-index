Use argparse, unless you already depend on click or want decorators and shell completion.

argparse is in the standard library, so the tool has no install step. It handles three subcommands through `add_subparsers()`.

Click is the better choice if you want decorator-based commands, nested command groups, or shell completion. It adds one dependency.
