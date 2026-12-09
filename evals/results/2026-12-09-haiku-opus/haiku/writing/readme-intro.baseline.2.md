## Introduction

`dotsync` keeps your dotfiles in step across all of your machines. Your shell configuration, editor settings, Git aliases, and terminal profiles live in one place, and `dotsync` makes sure each computer you use has the same setup.

Many developers copy dotfiles by hand, or keep a repository that they forget to pull. Over time the machines drift apart. A alias added on the laptop never reaches the desktop, and a fix made on a server gets lost. `dotsync` removes that manual work. It tracks the files you choose, stores them in a Git repository you control, and applies changes to any machine with a single command.

`dotsync` is designed to be simple:

- **Explicit:** You list the files to track. Nothing is synced unless you add it.
- **Safe:** Before it overwrites a file, it saves a backup. A `--dry-run` flag shows what would change.
- **Portable:** It runs on macOS and Linux, and it works with any Git host.
- **Private:** Secrets are never stored in plain text. Files marked as sensitive are excluded or encrypted.

The sections below explain how to install `dotsync`, set up your first repository, and sync a second machine.
