# <tool-name>

`<tool-name>` is a command line tool that keeps your dotfiles identical across the machines you use. Edit `~/.zshrc` on your laptop, run `<tool-name> sync` on your desktop, and the change is there.

## What it does

- Tracks the files you choose (shell config, editor settings, `~/.gitconfig`, anything under `$HOME`) in one repository you own.
- Links or copies them into place on each machine, [symlinks or copies (confirm)].
- Pulls changes made elsewhere and pushes yours, using [backend, e.g. a Git remote (confirm)].
- Handles per-machine differences: [mechanism, e.g. templates, profiles or overrides (confirm)], so a work laptop and a home server can share a base config and still differ where they need to.
- Reports a conflict when the same file changed on two machines. [Describe resolution behaviour (confirm)].

## Quick start

```sh
# install (see Installation for other methods)
<install command>

# on the first machine
<tool-name> init
<tool-name> add ~/.zshrc ~/.gitconfig
<tool-name> sync

# on every other machine
<tool-name> init <remote-url>
<tool-name> sync
```

[Replace with the real commands (example needed).]

## Status and platforms

Supported on [operating systems (confirm)]. Current version: [version]. [Stability note, e.g. pre-1.0 (confirm)].

See [Installation](#installation) to get started, or [Configuration](#configuration) for the file format.
