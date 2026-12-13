# Review the next page of a large change

Use `slop-code compare --page 1` to start a local review of one proposal or a pair. This option requires the full lowercase commit IDs of the base and each proposal. Keep the same IDs, proposal order and tool version across pages. Check that you have the Git objects locally.

## Compare two proposals

In a trusted checkout, replace the example branch names with yours. Resolve each branch once and keep the values in this shell.

```sh
base=$(git rev-parse --verify 'main^{commit}')
a=$(git rev-parse --verify 'proposal-a^{commit}')
b=$(git rev-parse --verify 'proposal-b^{commit}')
slop-code compare --base "$base" --head "$a" --against "$b" --page 1
```

If the report lists a second page, inspect it with the same IDs. Add `--json` to keep a report. Use a fresh filename for each page.

```sh
slop-code compare --base "$base" --head "$a" --against "$b" --page 2 --json > page-2.json
```

Omit `--against "$b"` on every page for a single proposal. Without `--page`, the original comparison still checks up to 512 paths on each side. Its ordering can differ. Always start a paged review at 1.

## Read the result

- A page has up to 512 distinct changed paths across both proposals. The same path appears on the same page in both. The examples manifest comes first, then Python, JavaScript and TypeScript sources, other live changes and finally deletions. A modification opposite a deletion counts once among live changes.
- In JSON, `page.number` starts at 1. `page.count` gives the number of pages, `page.size` the paths on this page and `page.total` the total distinct changed paths. An empty comparison has one empty page. Each side counts all omitted paths in `unscanned`, including earlier pages. A path seen on one side stays uncertain if the other side has omissions.
- Each partial report returns `incomplete` and exit code 2, including the last page. Inspect findings on every page. An invalid page or an unreadable inventory also returns 2 with an error. Check the message before continuing.
- Each invocation keeps the 2 MiB file and 32 MiB per-side read limits. Extra pages take extra work. Check calls and duplicates across page boundaries manually. Reading every page cannot establish that all related files were checked together.

Keep the original JSON files. The team console stores a separate review for each distinct summary and does not combine pages. Use a label such as `Checkout 2 of 4` to keep track. Avoid treating those entries as separate pull requests when interpreting team counts.
