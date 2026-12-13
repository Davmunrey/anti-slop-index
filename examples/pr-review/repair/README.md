# Review a suggested boundary fix

A free account may export 100 contacts. The proposed function refuses the hundredth contact. A paid account can export 120. Run these commands in this directory with Node 18+ and Python 3.9+ from the current source checkout.

```sh
node ../../../bin/anti-slop.cjs code repair export.ts
node ../../../bin/anti-slop.cjs code repair export.ts --json
node ../../../bin/anti-slop.cjs code repair export.ts --patch
```

Look for example 2 and a change from `<` to `<=`. The command tried the edit in memory and checked all four examples again. It leaves the original file alone. The patch includes source context. Keep it local and inspect it before using `git apply` in a clean checkout. Rerun the command and your project tests after applying it.

## Apply a reviewed edit

Work in a clean local checkout with a trusted manifest. Inspect the patch and copy the `proposed_sha256` value from the JSON preview. Pass that exact hash in place of `HASH`.

```sh
node ../../../bin/anti-slop.cjs code repair export.ts --apply HASH
git diff -- export.ts
node ../../../bin/anti-slop.cjs code repair export.ts
```

The command recomputes the edit, checks the staged bytes against the examples and verifies both inputs again. A different proposed hash stops the write. It replaces one writable, singly linked regular file and preserves its mode. Keep other writers out of the checkout during the command. The new file has a new identity and may lose extended attributes. Run the project tests before committing. A second run on a corrected file reports `clean`.

## Try a project rule

Run `slop-code repair path/to/file.ts --contracts trusted.json` at the root of your project with the current CLI. Supply a [manifest](../README.md#check-free-shipping) from a trusted revision. Only examples targeting the named file count. The checker reads small Python, JavaScript and TypeScript files as text and tries adding or removing equality on one comparison at a time. It runs neither the project nor a model.

For each failure, include a passing example one integer below and another one above, varying the same positional argument and holding the rest fixed. The checker offers a patch only if exactly one edit matches every example for the file. The examples can still miss a valid exception or a bug elsewhere.

| Exit | Result |
| --- | --- |
| 0 | Check `status` in `--json` for `clean`, `proposed` or `applied`. Only `applied` changed the file. |
| 1 | At least one example fails. No unique edit or insufficient controls. |
| 2 | Incomplete check or write. Check paths, syntax, permissions and the reviewed hash. Preview again after any changes. |

Use a regular UTF-8 file with printable text, tabs and LF line endings including the final newline. The limit is 16 KiB and 16 candidate comparisons, including matches in comments. Use simple project-relative names without spaces. JSON records hashes and case numbers without surrounding code. Only `--patch` writes source to standard output.
