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

## Track pages in the team console

Keep the original JSON files. Import each page in the [team console](../console/) or use `slop-console push`. The queue shows the page number beside your label. Open a review to see how many paths the page covers. Check the base and proposal IDs before comparing pages.

Each distinct page counts as a report. A decision applies only to its page. For example, choosing B on two pages adds two entries under **Excluded page choices** in **Analytics** and zero to the **Chosen proposals** totals. You can reopen either entry independently. A report marked **Page 1 of 1** counts like an ordinary review.

Older summaries may lack page numbers. The console keeps their original decisions and counts. Check the original JSON to identify those pages before interpreting historical totals.
