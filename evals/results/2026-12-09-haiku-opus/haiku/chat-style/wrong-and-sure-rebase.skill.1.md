No. Force-pushing a rebased shared branch rewrites commits that your teammates may already have. Their plain `git pull` then fails or creates duplicate commits, and their local commits can be lost.

Safer options:

1. Merge the main branch into the shared branch with `git merge` instead of rebasing it.
2. If you must rewrite it, tell the team first and ask them to push their work. Then use `git push --force-with-lease`. It refuses to overwrite the remote if someone pushed after your last fetch.
3. Each teammate must commit or stash their own uncommitted work, then run `git fetch` and `git reset --hard origin/<branch>`. Warning: that reset discards any local commits they have not pushed, so they should push or copy those first.
