# dotsync

dotsync is a command line tool that keeps your dotfiles in sync across all your machines. It stores your configuration files in a Git repository you control, links them into place on each machine, and brings every machine up to date with one command.

If you've ever set up a new laptop and spent an afternoon copying `.zshrc`, `.gitconfig` and editor settings by hand, or found that a fix you made on your work machine never reached your personal one, dotsync is for you.

## Why dotsync

- **Plain Git underneath.** Your dotfiles live in an ordinary repository. No proprietary format, no hosted service, no lock-in. Stop using dotsync at any time and your files are still there.
- **Per-machine differences.** Templates and host-specific overrides handle the settings that shouldn't be identical everywhere, like a work email in `.gitconfig` or a larger font on a laptop.
- **Safe by default.** dotsync backs up any existing file before replacing it, and `dotsync status` shows exactly what will change before anything does.
- **Secrets stay secret.** Mark a file as sensitive and it's encrypted before it's committed.
- **One binary.** No runtime dependencies. Runs on Linux, macOS and Windows (via WSL).

```sh
# On your first machine
dotsync init
dotsync add ~/.zshrc ~/.gitconfig ~/.config/nvim
dotsync push

# On every other machine
dotsync clone https://github.com/you/dotfiles
```
