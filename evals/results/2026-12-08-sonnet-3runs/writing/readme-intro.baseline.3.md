# dotsync

**Keep your dotfiles in sync across every machine you use.**

`dotsync` is a fast, lightweight command line tool that manages your configuration files and keeps them consistent across laptops, desktops, servers, and virtual machines. Edit your `.zshrc`, `.vimrc`, or `.gitconfig` once, and your changes follow you everywhere.

## Why dotsync?

Most of us have at least a few machines, and their setups slowly drift apart. A handy alias lives on one laptop but not the other. A tweak to your editor config gets lost when you reinstall. Existing solutions often mean writing symlink scripts by hand or learning a complex framework. `dotsync` aims to make the common case simple.

## Features

- **Simple setup.** Point `dotsync` at the files you want to track and it handles the rest.
- **Works with your own storage.** Sync through a Git repository, a remote server, or a shared folder.
- **Safe by default.** Existing files are backed up before anything is overwritten, and you can preview changes with a dry run.
- **Per-machine overrides.** Keep shared settings common and add local differences for work and personal machines.
- **Cross-platform.** Runs on Linux, macOS, and Windows with a single static binary and no runtime dependencies.
- **Secret-aware.** Warns you before tracking files that look like they contain keys or tokens.

## Quick start

```sh
# Install
curl -fsSL https://example.com/install.sh | sh

# Start tracking a file
dotsync add ~/.zshrc

# Push your changes
dotsync push

# On another machine, pull them down
dotsync pull
```

See the sections below for installation options, configuration, and a full command reference. Contributions are welcome, and the project is released under the MIT License.
