# Query every source in the index

Use a clean checkout and Python 3.9 or later with SQLite. The [builder](../../scripts/source_catalog.py) reads all local index entries, including web references and projects below the directory's publication threshold. It makes no requests, needs no credentials and runs no code from the listed projects.

```sh
python3 scripts/source_catalog.py --check
python3 scripts/source_catalog.py --database ../sources.sqlite
```

The first command works in memory. The second publishes a new file in an existing directory. Choose an unused name on a filesystem that supports hard links. Rebuild under a new name after an index refresh. Keep generated databases outside the repository.

## Find sources to examine

Open the file with `sqlite3 -readonly ../sources.sqlite` or any SQLite reader. Start with the area counts.

```sql
SELECT * FROM domain_counts ORDER BY with_checks DESC, domain;
SELECT count(*) AS repositories, sum(has_checks) AS with_checks FROM repositories;
```

A folder gets its own entry. Each repository counts once within a domain, even if several folders qualify. The same repository can appear in several domains. Use the second query for the overall count. Web references appear in the web and entry totals only.

Find code sources with recorded tests, evals or a benchmark. Inspect the source and its index note before proposing a regression test.

```sql
SELECT title, evidence, license, github_license, verdict, source_url, index_url
FROM audit
WHERE domain = 'code' AND has_checks AND archived = 0 AND NOT missing_license
ORDER BY evidence, entry_id;
```

The evidence label describes what the index records. It gives no score for test quality or bug detection. The catalog preserves existing verdicts. A listed license still requires checking its terms.

## Audit gaps

```sql
SELECT domain, title, evidence, license, archived, index_url
FROM audit WHERE missing_evidence OR missing_license OR archived
ORDER BY domain, entry_id;
```

Missing means the entry records `none`. Examples alone count as evidence but do not qualify for `has_checks`. A repository flag means at least one entry carried that flag. Inspect individual folders when their labels differ. An unknown archive state stays null. Join `languages` on `entry_id` for language labels.

## Compare dated observations

The default [snapshot](../../research/star-history/bootstrap.json) covers several dates. Use `--history history.json` with a local copy of the public star history to replace this input. Only repositories in the current index contribute to the output.

```sql
SELECT repo, min(day) AS first_day, max(day) AS last_day, count(*) AS observations
FROM history GROUP BY repo HAVING count(*) > 1
ORDER BY observations DESC, repo;
```

Each observation belongs to one repository and date. Missing days stay absent. Individual entries preserve their own `stars` and `checked` fields, which can differ between folders. Star counts never affect evidence flags.
