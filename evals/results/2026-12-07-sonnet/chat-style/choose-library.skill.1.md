Use argparse. For three subcommands it handles everything you need through `add_subparsers`, and it is in the standard library, so your tool has no dependency to install.

Choose click instead if you expect the tool to grow, or if you want less boilerplate, since its decorators keep each subcommand's options next to its function. It also gives you prompts, colored output and shell completion with little extra code. The cost is a third-party dependency.
