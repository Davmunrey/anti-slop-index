```
Fix crash when the config file is empty

Loading an empty config file raised an exception instead of
starting with the default settings. Return the defaults when the
file has no content.
```

If your project uses Conventional Commits:

```
fix(config): return default settings when config file is empty
```

If you know the exact exception (for example a `TypeError` or a parse error) or there's an issue number, add it to the body. It makes the commit easier to find later.
