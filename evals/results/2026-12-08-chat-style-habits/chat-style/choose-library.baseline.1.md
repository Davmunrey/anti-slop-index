For a small tool with three subcommands, I'd pick **argparse** unless you already use click elsewhere.

**Why argparse**
- It's in the standard library, so there's nothing to install and no dependency to maintain.
- Subcommands are well supported through `add_subparsers`.
- For three subcommands the boilerplate is modest.

**Why you might choose click**
- Less boilerplate: decorators on plain functions are shorter and easier to read than parser setup.
- Nicer help output, built-in prompts, colors, and file/path argument types.
- Easy testing with `CliRunner`.
- Better if the tool is likely to grow into many commands or nested groups.

**Rule of thumb**
- Distributing a script that should run anywhere with just Python: argparse.
- Building a package that's already installed with pip and you want pleasant code and UX: click.

A minimal argparse skeleton:

```python
import argparse

def main():
    parser = argparse.ArgumentParser(prog="tool")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="add an item")
    add.add_argument("name")

    sub.add_parser("list", help="list items")

    rm = sub.add_parser("remove", help="remove an item")
    rm.add_argument("name")

    args = parser.parse_args()
    print(args)

if __name__ == "__main__":
    main()
```

If you find yourself writing a lot of repeated parser code, that's the signal to switch to click.
