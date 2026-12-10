# [tool name]

[tool name] is a command line tool that syncs your dotfiles across machines. It keeps one copy of files such as `.zshrc`, `.gitconfig` and `.config/nvim` in [storage: a git repository, a remote directory or similar (confirm)] and applies that copy on every machine you use.

Dotfiles drift. You fix a shell alias on your laptop, forget to copy it to your work desktop, and a month later the two machines behave differently. With [tool name], a change made on one machine is available on the others with one command: `[sync command (confirm)]`.

What it does:

- Tracks the files you choose and stores them in [storage location].
- Pulls changes onto another machine and updates the files there, using [symlinks or copies (confirm)].
- [What happens when the same file changed on two machines (confirm)].

Requirements: [supported platforms, runtime and version]. Licence: [licence].

Next: [Installation](#installation) and [Quick start](#quick-start).
