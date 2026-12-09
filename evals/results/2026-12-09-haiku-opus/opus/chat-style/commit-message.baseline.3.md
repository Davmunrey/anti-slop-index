```
Return default settings when the config file is empty

Loading an empty config file caused a crash instead of producing
usable settings. Treat an empty file as having no overrides and
return the default settings, so the program starts normally.
```

If your project uses Conventional Commits:

```
fix(config): return default settings when config file is empty
```
