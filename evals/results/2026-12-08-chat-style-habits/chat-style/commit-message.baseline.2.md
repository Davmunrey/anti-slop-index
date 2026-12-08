```
Fix crash on empty config file

Loading an empty config file raised an error because the parser
returned nothing and the caller assumed a dictionary. Return the
default settings when the file is empty instead.
```

If your project uses Conventional Commits, use this subject line instead: `fix(config): return defaults when config file is empty`
