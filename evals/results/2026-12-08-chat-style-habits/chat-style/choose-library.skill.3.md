Use argparse. Three subcommands is well within what it handles, it ships with Python, and it adds no dependency to install or pin.

Pick click instead if you expect the tool to grow (many more subcommands, prompts, colored output, shell completion) or if you already depend on it. Its decorator style is shorter to write, but it is a third-party package.
