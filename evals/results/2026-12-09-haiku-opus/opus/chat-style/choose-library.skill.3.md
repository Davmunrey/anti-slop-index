argparse. Three subcommands fit in `add_subparsers()` without much code, and the tool runs anywhere Python does with nothing to install.

Choose click instead if the tool will be installed with pip anyway and you want any of these:

- Less boilerplate: each subcommand is a decorated function, and its arguments are function parameters.
- Easier tests: `click.testing.CliRunner` runs a command in-process and captures its output and exit code.
- Built-in prompts, confirmation flags, file arguments and coloured output.
