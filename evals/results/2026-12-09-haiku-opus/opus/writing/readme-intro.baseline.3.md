# dotsync

Keep your dotfiles in sync across every machine you use.

dotsync is a command line tool that manages your shell, editor and tool configuration from a single Git repository. It links your files into place on each computer, pulls in changes you made on other machines, and tells you when a local file has drifted from the version in the repository.

If you work on more than one machine, you have probably copied a `.zshrc` by hand, lost track of which laptop has the newest `.gitconfig`, or rebuilt a fresh setup from memory. dotsync replaces that with one repository and two commands:

```sh
dotsync init git@github.com:you/dotfiles.git
dotsync sync
```

What it gives you:

- **Plain Git underneath.** Your dotfiles live in an ordinary repository, so you keep full history and diffs, and you can stop using dotsync at any time without migrating anything.
- **Per-machine differences.** Apply different files or values by hostname, operating system or tag, so your work laptop and home server each get the right setup.
- **Safe changes.** dotsync backs up any existing file before replacing it, and `dotsync status` shows exactly what would change before anything is written.
- **No secrets in Git.** Reference tokens and keys from your system keychain or password manager instead of committing them.

dotsync is a single binary with no runtime dependencies. It runs on Linux, macOS and Windows (via WSL), and it is released under the MIT License.
