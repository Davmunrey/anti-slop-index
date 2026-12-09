Usually, yes. package-lock.json records the exact versions npm installed, and npm install rebuilds it from package.json. Before you do it:

1. Commit or stash your changes, so you can get back to the current state if something goes wrong.
2. Delete the lock file and the node_modules folder, then run `npm install`.
3. Check the diff of package-lock.json. Versions may have moved within the ranges in package.json, so run your tests.

If the conflict is between peer dependencies, `npm install --legacy-peer-deps` can get past it, but treat that as a stopgap and fix the version ranges when you can.
