```
Fix crash when config file is empty

Loading an empty config file raised an exception, because the parser
returned None and the code expected a mapping. Treat an empty file as
"no overrides" and return the default settings instead.
```

If your project uses Conventional Commits:

```
fix(config): return default settings when config file is empty
```

Adjust the body if the cause was different, for example a `JSONDecodeError` rather than `None`. If there's an issue number, add a line like `Fixes #123`.
