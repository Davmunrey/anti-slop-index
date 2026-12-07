# dotsync

**Keep your dotfiles in sync across every machine you use.**

dotsync is a lightweight, open-source command line tool that syncs your configuration files (your `.bashrc`, `.vimrc`, `.gitconfig`, and everything else) across laptops, desktops, and servers. Set up a new machine in seconds, and never wonder which computer has your latest shell aliases again.

## Why dotsync?

Dotfiles represent years of small tweaks that make your environment feel like home. But copying them between machines by hand is tedious, and it is easy to end up with slightly different configurations in different places. Existing solutions often require a heavy framework, a pile of symlink scripts, or a lot of manual bookkeeping.

dotsync takes a simpler approach.

## Features

- **One command to sync.** Run `dotsync push` on one machine and `dotsync pull` on another.
- **Works with your existing files.** No need to move or rename anything. Point dotsync at your files and it tracks them in place.
- **Per-machine overrides.** Keep a shared base configuration and add machine-specific tweaks for work, home, or servers.
- **Safe by default.** Existing files are backed up before they are overwritten, and `dotsync diff` shows exactly what will change.
- **Flexible storage.** Sync through a Git repository, a cloud folder, or any remote reachable over SSH.
- **Cross-platform.** Runs on Linux, macOS, and Windows (via WSL).
- **Single binary.** No runtime dependencies to install.

## Quick start

```sh
# Install
curl -fsSL https://example.com/dotsync/install.sh | sh

# Start tracking your dotfiles
dotsync init
dotsync add ~/.bashrc ~/.gitconfig

# Push them to your remote
dotsync push

# On another machine
dotsync pull
```

See the [Installation](#installation) and [Usage](#usage) sections below for details, and the [Contributing](#contributing) guide if you would like to help improve dotsync.
