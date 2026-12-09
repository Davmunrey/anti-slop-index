Return default settings when the config file is empty

Loading an empty config file caused a crash. An empty file now counts as having no overrides, so the loader returns the default settings instead.
