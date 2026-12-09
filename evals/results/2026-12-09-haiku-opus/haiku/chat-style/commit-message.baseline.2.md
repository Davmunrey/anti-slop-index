Fix crash on empty config file

Loading an empty config file raised an exception. The loader now
returns the default settings when the file is empty, so startup
completes as it does for a missing file.
