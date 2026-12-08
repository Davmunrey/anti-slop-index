Fix crash when config file is empty

Loading an empty config file raised an error because the parser
returned nothing and the caller expected a mapping. Return the
default settings in that case instead.
