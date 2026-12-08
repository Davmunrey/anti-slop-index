# dotsync

dotsync is a command line tool that keeps your dotfiles the same on every machine you use. It tracks files such as `~/.zshrc`, `~/.gitconfig` and `~/.config/nvim/`, stores them in a repository you control, and copies changes between that repository and each machine.

## The problem

You edit your shell config on your laptop. A week later, on your work machine, the alias you added is missing, and you copy the file over by hand and overwrite a change you made there. dotsync records which files it manages and what changed on each machine, so you can see the difference before anything is overwritten.

## What it does

- Tracks a list of files and directories in a single config file.
- Pushes local changes to your remote repository and pulls changes made on other machines.
- Shows a diff before it overwrites a file, and asks you to choose when both sides changed.
- Applies per-machine differences, for example a different `gitconfig` email on a work laptop. (Confirm this feature exists before keeping this line.)

## What it does not do

dotsync does not install packages or run setup scripts. It does not encrypt files, so keep secrets such as SSH keys and API tokens out of the tracked list. (Adjust to match the actual behaviour.)

## Install

```sh
# Replace with the real install command
```

## Quick start

```sh
dotsync init
dotsync add ~/.zshrc
dotsync push
```

On a second machine, run `dotsync init <your-repo-url>` and then `dotsync pull`. (Check the command names against the real CLI.)

Requirements: [supported operating systems and runtime]. Licence: [licence].
