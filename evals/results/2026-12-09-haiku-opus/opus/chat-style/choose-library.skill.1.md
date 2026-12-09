Use argparse. Three subcommands fit easily with `add_subparsers()`, and the tool stays free of dependencies, so it runs on any Python 3 without a `pip install`.

Choose click instead if any of these apply:

- You expect the set of commands to grow, or to nest commands in groups.
- You want built-in prompts, hidden password input, colored output or progress bars.
- You want to test commands with `click.testing.CliRunner` instead of calling your entry point with a fake argument list.
- The tool is already installed as a package with other dependencies, so one more costs nothing.
