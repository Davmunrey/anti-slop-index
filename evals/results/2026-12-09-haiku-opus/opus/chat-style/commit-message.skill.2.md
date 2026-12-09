Fix crash when the config file is empty

Loading an empty config file crashed instead of producing settings.
Return the default settings in that case.
