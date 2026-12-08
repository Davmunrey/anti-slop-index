Use argparse. Three subcommands are well within what it handles, and it ships with Python, so your tool gets no dependency.

Choose click instead if you expect the tool to grow past a handful of commands, or if you prefer declaring commands as decorated functions, with prompts and colored output built in. The cost is one installed dependency for every user of your tool.
