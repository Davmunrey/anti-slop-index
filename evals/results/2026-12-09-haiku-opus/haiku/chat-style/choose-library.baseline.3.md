For three subcommands, argparse is a good choice if you want no dependencies. It is in the standard library, and subparsers handle subcommands well.

Choose click if you want less boilerplate and nicer help output, and you do not mind adding a dependency. Its decorators make subcommands short to write, and it handles things like prompts and colored output well.

Quick rule:
- Use argparse if the tool should install with nothing extra, or if it is small and you want to keep it simple.
- Use click (or typer, which is built on click) if you expect the CLI to grow or you prefer decorators.

With only three subcommands, either will work. Argparse is the lower-risk default.
