Yes, usually. Deleting package-lock.json and running npm install rebuilds it from package.json, and that can change the versions of other packages too.

1. Save a copy of the current lock file, or make sure it is committed, so you can go back.
2. Delete package-lock.json and node_modules.
3. Run npm install.
4. Run your tests and build. Confirm they pass.
5. Read the diff of package-lock.json before you commit it.

If the conflict is between two packages in package.json, changing one version there is often a smaller fix. Run `npm ls <package-name>` to see which versions clash.
