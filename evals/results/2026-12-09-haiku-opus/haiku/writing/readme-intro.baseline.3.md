# Introduction

dotsync keeps your dotfiles in step across every machine you use. Your shell configuration, editor settings, git aliases, and terminal themes live in one place, and dotsync makes sure each computer gets the same setup without manual copying.

Most people start with a folder of dotfiles in a git repository and a script that creates symbolic links. That works until a second machine has different paths, a third needs a private token, or a change on a laptop is forgotten on the desktop. dotsync handles those cases. It tracks which files you manage, applies machine-specific overrides, and tells you when a file has drifted.

dotsync is a single binary with no runtime dependencies. It runs on macOS and Linux. Windows support is in progress.

With dotsync you can:

- Add a file to your managed set with `dotsync add ~/.zshrc`
- Preview changes on a machine with `dotsync diff`
- Apply the configuration with `dotsync apply`
- Keep secrets out of the repository with an encrypted local store

The rest of this document explains how to install dotsync, set up your first repository, and write per-machine overrides.
