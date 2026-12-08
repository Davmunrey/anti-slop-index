```
Fix crash when config file is empty

Loading an empty config file raised an error because the parser
returned nothing and the caller tried to read keys from it. Return
the default settings in that case instead.
```

A shorter one-line version if you prefer:

```
Return default settings when config file is empty
```
