# Introduction

Dotsync keeps your dotfiles in step across every machine you use. Edit your shell configuration on a laptop, and the same change appears on your desktop, your server, and your other workstations, without copying files by hand or maintaining a patchwork of symlinks.

Dotfiles hold the settings that make a computer feel like yours: shell aliases, editor preferences, git configuration, and terminal themes. Over time these files drift apart as you tweak each machine. Dotsync gives you one source of truth, stored in a git repository you control, and applies it wherever you need it.

Dotsync is a small command line tool. It works on Linux and macOS, and it does not require a daemon or a background service. You run it when you want to pull or push changes, and it shows you a clear diff before it touches anything.

Key features:

- Track any file in your home directory with a single command
- Keep machine-specific overrides separate from shared settings
- Preview changes with a diff before applying them
- Back up existing files automatically before replacing them

Dotsync is open source and released under the MIT licence. Read on to install it, set up your first repository, and sync your first machine.
