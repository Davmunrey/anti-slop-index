The query is valid and does what you intend: it returns shipped orders, newest first. Three changes are worth making:

1. Replace `SELECT *` with the columns you need. It is clearer, and it keeps working if someone adds a large column later.
2. Add `LIMIT`, for example `LIMIT 50`, if the table can grow large. Without it, the query returns every shipped order.
3. If the query is slow on a large table, an index on `(status, created_at)` helps. Check with `EXPLAIN` before adding one.

Also confirm that `created_at` is a timestamp column and not text, or the sort order will be wrong.
