Either will work fine at that size. The deciding question is whether you mind adding a dependency.

**Use argparse if:**
- you want zero dependencies (it's in the standard library)
- the tool is a single script people copy around or run in environments where they can't easily `pip install`
- the subcommands are simple: a few flags and positional arguments each

**Use click if:**
- you're packaging the tool anyway (`pip install`, `pipx`), so one dependency costs nothing
- you want less boilerplate and nicer help output
- you expect it to grow, or you want prompts, confirmation, colored output or file handling built in
- you want to test it easily (`click.testing.CliRunner` is very convenient)

**My take:** for three subcommands, argparse is enough and keeps things simple. If you're already distributing it as a package, I'd pick click because it's more pleasant to write and maintain.

For comparison, here's the same structure in each.

argparse:

```python
import argparse

def main():
    parser = argparse.ArgumentParser(prog="tool")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a new project")
    p_init.add_argument("name")

    p_run = sub.add_parser("run", help="Run the project")
    p_run.add_argument("--verbose", action="store_true")

    sub.add_parser("clean", help="Remove build files")

    args = parser.parse_args()
    if args.command == "init":
        print(f"init {args.name}")
    elif args.command == "run":
        print(f"run verbose={args.verbose}")
    elif args.command == "clean":
        print("clean")

if __name__ == "__main__":
    main()
```

click:

```python
import click

@click.group()
def cli():
    pass

@cli.command()
@click.argument("name")
def init(name):
    """Create a new project."""
    click.echo(f"init {name}")

@cli.command()
@click.option("--verbose", is_flag=True)
def run(verbose):
    """Run the project."""
    click.echo(f"run verbose={verbose}")

@cli.command()
def clean():
    """Remove build files."""
    click.echo("clean")

if __name__ == "__main__":
    cli()
```

If you like the click style but want type hints to drive the arguments, Typer (built on click) is also worth a look.
