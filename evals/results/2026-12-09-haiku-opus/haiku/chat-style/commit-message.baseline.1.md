Return default settings when the config file is empty

Loading an empty config file crashed the program. The loader now treats an empty file as no settings and returns the default settings instead.
