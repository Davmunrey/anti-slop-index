For three subcommands, either works. My pick depends on whether you want dependencies.

Use argparse if:
- You want no dependencies. It's in the standard library, which is handy for a small tool people install or run as a script.
- You're fine with a bit of boilerplate: `add_subparsers()`, one parser per subcommand, and dispatching on `args.command`.

Use click if:
- You don't mind adding a dependency.
- You want less code. Subcommands are just decorated functions, and options, help text, prompts and colored output come cheaply.
- You expect the tool to grow.

For a small tool I'd start with argparse and avoid the dependency. If the setup code starts to feel clumsy, or you want nicer output, switching to click is a small job at this size. If you're already using click elsewhere, or you're packaging the tool for others to install anyway, just use click.

A click version with three subcommands looks like this:

```python
import click

@click.group()
def cli():
    pass

@cli.command()
@click.argument("name")
def add(name):
    click.echo(f"added {name}")

@cli.command()
def list():
    ...

@cli.command()
@click.argument("name")
def remove(name):
    ...

if __name__ == "__main__":
    cli()
```
