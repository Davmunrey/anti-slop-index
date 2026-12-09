# [tool-name]

[tool-name] is a command line tool that keeps your dotfiles the same on every machine you use. You tell it which files to track, such as `~/.zshrc`, `~/.gitconfig` or `~/.config/nvim/`, and it copies changes from one machine to the others [mechanism needed: for example, through a Git repository you own].

On a new machine, `[command needed]` downloads your tracked files and puts each one where it belongs [symlinked or copied: say which]. After that, changes travel between machines [when: on a manual command, on a schedule, or when a file is saved].

[If supported: how [tool-name] handles settings that differ between machines, such as a work email address in `.gitconfig` that should only appear on your work laptop.]

[tool-name] runs on [supported operating systems] and is released under the [licence] licence.
