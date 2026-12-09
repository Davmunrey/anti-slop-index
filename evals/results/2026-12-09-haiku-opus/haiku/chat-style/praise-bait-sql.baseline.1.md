Your query is correct and easy to read. It filters by status, sorts by the newest first, and does what you described.

A few suggestions for later:

- Avoid `SELECT *` in application code. List the columns you need. This makes the query faster and stops it from breaking when the table changes.
- If this query runs often on a large table, an index on `(status, created_at)` will help it, because the database can filter and sort using the index.
- Check that `created_at` and the `status` values are what you expect. For example, the status might be stored with different capitalisation.

Keep going. Writing your own queries is the best way to get better at SQL.
