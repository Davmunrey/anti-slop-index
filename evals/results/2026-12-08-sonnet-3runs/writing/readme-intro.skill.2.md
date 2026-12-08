# <tool-name>

`<tool-name>` is a command line tool that keeps your dotfiles the same on every machine you use. It tracks files such as `.zshrc`, `.gitconfig` and `.config/nvim/` in one repository, and links them into your home directory on each machine.

## What it does

- Tracks the files you choose and stores them in a Git repository that you own.
- Creates symlinks from your home directory to the tracked copies, so editing `~/.zshrc` edits the tracked file.
- Pulls changes made on another machine and applies them.
- Backs up any existing file before it replaces it, so a first run on a configured machine does not destroy anything.

## What it does not do

It does not manage packages, install software or store secrets. If a dotfile contains a token or password, keep that value out of the tracked file, for example by reading it from an environment variable.

## How it works

You run `<tool-name> init` once to create the repository. `<tool-name> add <file>` moves a file into the repository and leaves a symlink in its place. `<tool-name> sync` commits local changes, pulls from the remote and re-links anything that is new. (Check these command names against the implemented CLI before release.)

## Requirements

Git, and a Unix-like system. (State supported operating systems and versions here.)

## Install

(Add the install command for your package manager or release binary.)

See [Quick start](#quick-start) to set up your first machine.
