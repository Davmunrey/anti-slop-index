# dotsync

**Keep your dotfiles in sync across all your machines.**

dotsync is an open-source command line tool that manages and synchronizes your configuration files (`.zshrc`, `.vimrc`, `.gitconfig`, and the rest) across laptops, desktops, and servers. Set up a new machine in minutes, and keep every environment consistent from then on.

## Why dotsync?

Dotfiles are personal. You spend years tuning your shell, editor, and tools, and then you sit down at a new computer and have to start over. Copying files by hand, maintaining a tangle of symlinks, or writing one-off scripts is tedious and easy to get wrong.

dotsync makes this simple:

- **One command to sync.** Push your latest changes from one machine and pull them on another.
- **Safe by default.** Existing files are backed up before anything is overwritten.
- **Per-machine overrides.** Use different settings for work and personal machines, or for macOS and Linux, without maintaining separate repositories.
- **Works with what you have.** Store your dotfiles in a Git repository, a cloud folder, or any remote you can reach over SSH.
- **Secrets stay private.** Sensitive files can be encrypted or excluded.
- **Lightweight.** A single binary with no runtime dependencies.

## Quick start

```sh
# Install
brew install dotsync

# Initialize and track a file
dotsync init
dotsync add ~/.zshrc

# Push your changes
dotsync push

# On another machine
dotsync pull
```

See the [documentation](docs/) for installation options, configuration, and advanced usage.

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## License

MIT
