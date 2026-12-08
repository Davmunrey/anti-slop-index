Use argparse. For three subcommands it is enough, it is in the standard library, and it adds no dependency to install or keep updated.

Choose click instead if you want less boilerplate (decorators instead of `add_subparsers` and `set_defaults`), built-in prompts, colored output, or easy command testing with `CliRunner`. The cost is one third-party dependency.

If the tool may grow to many subcommands or nested groups, start with click.
