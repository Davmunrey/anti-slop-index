Fix crash when the config file is empty

Loading an empty config file crashed the program. Return the default
settings instead, as if no options had been set.
