# dotsync

**Keep your dotfiles in sync across every machine you use.**

dotsync is a fast, lightweight command line tool that syncs your configuration files, such as `.bashrc`, `.vimrc`, `.gitconfig`, and anything else in your home directory, across all of your computers. Set up a new laptop in minutes, and never wonder which machine has your latest shell tweaks again.

## Why dotsync?

Most of us customize our environments over years, and those settings end up scattered across work laptops, personal desktops, and remote servers. Copying files by hand is tedious and error-prone. Other tools can solve the problem, but they often demand a complicated setup or a particular workflow. dotsync aims to be simple, predictable, and out of your way.

## Features

- **One command to sync.** Run `dotsync push` on one machine and `dotsync pull` on another.
- **Works with any backend.** Store your files in a Git repository, a cloud folder, or a plain remote server over SSH.
- **Safe by default.** Existing files are backed up before they are overwritten, and you can preview every change with `--dry-run`.
- **Per-machine overrides.** Keep shared settings in common and add machine-specific tweaks where needed.
- **Cross-platform.** Runs on Linux, macOS, and Windows (WSL).
- **No dependencies.** Distributed as a single static binary.

## Quick start

```sh
# Install
curl -sSL https://example.com/install.sh | sh

# Initialize and track a file
dotsync init
dotsync add ~/.zshrc

# Push your changes
dotsync push
```

On your next machine, install dotsync, run `dotsync pull`, and your setup is ready.

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request.
