# dotsync

dotsync keeps your dotfiles in sync across every machine you use. Your shell config, editor settings, Git config and other configuration files live in a single Git repository. dotsync links them into place, pulls in changes made on your other machines, and pushes up the edits you make locally.

```sh
dotsync init git@github.com:you/dotfiles.git
dotsync sync
```

## Why dotsync?

Most people manage dotfiles with a Git repository, a hand-written install script and a pile of symlinks. That works until you have three machines: a work laptop that needs a different email in `.gitconfig`, a personal desktop, and a server where half your config doesn't apply. dotsync handles those cases so you don't have to keep a script up to date for them.

## Features

- **One command to sync.** `dotsync sync` pulls remote changes, applies them, then commits and pushes your local edits.
- **Per-machine differences.** Use templates and host-specific files for settings that vary between machines, such as work and personal email addresses.
- **Symlink or copy.** Files are symlinked into place by default, or copied where symlinks cause problems.
- **Safe by default.** Existing files are backed up before they are replaced, and you see a diff before any change is applied.
- **Secrets stay out of plain text.** Sensitive files can be stored encrypted in the repository.
- **Plain Git underneath.** Your dotfiles are an ordinary Git repository. You can inspect them, edit them by hand, or stop using dotsync at any time without migrating anything.
- **Single binary.** Runs on Linux and macOS with no runtime dependencies.
