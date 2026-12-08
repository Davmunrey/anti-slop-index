Return default settings when config file is empty

Loading an empty config file crashed because the parser returned
nothing and the caller tried to read keys from it. Return the default
settings in that case, so an empty file behaves like a missing one.
