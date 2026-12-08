# (toolname)

(toolname) is a command line tool that keeps your dotfiles in sync across machines. You keep your configuration files (shell, editor, git and so on) in one repository, and the tool links them into place on each computer and pulls changes from the others.

## What it does

- Tracks files from your home directory in a single repository, without moving the originals out of reach of the programs that read them.
- Creates symlinks from the repository to the locations each program expects.
- Pushes your changes and pulls the latest ones from your remote with one command.
- Reports files that differ between machines before it overwrites anything.
- Lets you set per-machine overrides, so a laptop and a server can share a base config and differ where they need to. (Confirm this feature exists before publishing.)

## Install

(Installation command or commands.)

## Quick start

```sh
(toolname) init
(toolname) add ~/.zshrc
(toolname) sync
```

(Replace these with the real command names and flags.)

On a second machine, clone your repository and run `(toolname) sync` to link the files.

## Requirements

(Supported operating systems, required version of Git or other runtime.)

## Documentation

See (link to docs) for configuration, per-machine overrides and troubleshooting. Report bugs and request features in (link to issue tracker). Contributions are described in CONTRIBUTING.md.

## License

(Licence name.)
