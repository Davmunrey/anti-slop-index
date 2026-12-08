```
Return default settings when config file is empty

Loading an empty config file raised an error because the parser
returned nothing and the caller assumed a dict. Treat an empty file
the same as a missing one and fall back to the default settings.
```
