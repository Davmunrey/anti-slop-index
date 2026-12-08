Fix crash on empty config file

Loading an empty config file raised an error because the parser
returned nothing and the caller expected a mapping. Return the
default settings when the file is empty.
