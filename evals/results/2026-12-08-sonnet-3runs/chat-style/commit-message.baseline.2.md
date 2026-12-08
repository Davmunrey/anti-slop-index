Fix crash on empty config file

Loading an empty config file raised an error because the parser
returned nothing and the caller tried to read keys from it. Return
the default settings when the file is empty instead.
