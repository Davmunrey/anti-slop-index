Fix crash when config file is empty

Loading an empty config file raised an error because the parser
returned no data and the caller assumed a populated mapping. Return
the default settings in that case instead of crashing.
