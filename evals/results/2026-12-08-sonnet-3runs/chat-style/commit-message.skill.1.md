Fix crash when config file is empty

Loading an empty config file raised an error because the parsed
result was empty and the code assumed it held at least one key.
Return the default settings instead when the file has no content.
