Use argparse. Three subcommands is well within what it handles with `add_subparsers`, it is in the standard library, and it adds no dependency to install or pin.

Choose click instead if you want less boilerplate, type conversion from function signatures, and built-in prompts or colored output, and you accept one extra dependency. Click does not need to be the answer for three subcommands; it starts to pay off as the tool grows to many commands or nested groups.
