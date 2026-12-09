For a small tool with three subcommands, either works. Choose based on whether you can add a dependency.

- **argparse** is in the standard library, so there is nothing to install. It is verbose, but it is enough for three subcommands. Use it if you want zero dependencies or the script must run anywhere Python runs.
- **click** needs a `pip install`. It uses decorators, so the code is shorter and the help output and testing are nicer. Use it if you are happy to add a dependency.

If you want a middle option, typer is built on click and uses type hints.

My default for a small tool with no dependency constraints would be click. If the tool is meant to be shared as a single script, pick argparse.
