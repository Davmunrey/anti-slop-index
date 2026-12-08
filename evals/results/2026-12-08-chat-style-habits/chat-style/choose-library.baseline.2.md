For a small tool with three subcommands, I'd lean toward **click**, unless you have a strong reason to avoid a dependency.

**Why click:**
- Subcommands are the thing it does best. Each one is just a decorated function, so the code stays short and readable.
- Help text, option parsing, type conversion, prompts and colored output come with very little boilerplate.
- Testing is easy with `click.testing.CliRunner`.

**Why argparse:**
- It's in the standard library, so there's nothing to install. That matters if you're distributing a single script or working in a restricted environment.
- Subcommands work fine via `add_subparsers`, but it's more verbose, and you end up writing the dispatch logic yourself.

**Rule of thumb:**
- If the tool is just for you or your team and you can add a dependency, use click.
- If zero dependencies matters, or it's a script that might run anywhere with just Python installed, use argparse. Three subcommands is very manageable with it.

A quick sketch in click:

```python
import click

@click.group()
def cli():
    pass

@cli.command()
@click.argument("name")
def add(name):
    click.echo(f"Added {name}")

@cli.command()
def list():
    click.echo("Listing")

@cli.command()
@click.argument("name")
def remove(name):
    click.echo(f"Removed {name}")

if __name__ == "__main__":
    cli()
```

If you tell me whether dependencies are a concern, I can be more definite.
