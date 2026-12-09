Yes, as long as package-lock.json is committed to Git, so you can restore it. But it is a blunt fix: npm then re-resolves every package to the newest version its range in package.json allows, not only the conflicting one, so you can pick up unrelated upgrades and the bugs that come with them.

Try a targeted fix first:

1. Run `npm ls <conflicting-package>` to see which of your dependencies require the clashing versions.
2. Upgrade the dependency that pulls in the old version with `npm install <dependency>@<version>`.
3. If one version has to win everywhere, pin it with `overrides` in package.json (npm 8.3 or newer) and run `npm install`.

If you do regenerate the lockfile:

1. Make sure the current lockfile is committed, so `git checkout package-lock.json` brings it back.
2. Delete `node_modules` as well as `package-lock.json`, then run `npm install`.
3. Run your tests and read the lockfile diff before you commit it.
