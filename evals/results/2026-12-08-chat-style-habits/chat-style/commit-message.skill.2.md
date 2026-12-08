Fix crash on empty config file

Loading an empty config file raised an error because the parser
returned nothing. Return the default settings in that case instead.
