The query is correct. It returns every shipped order, newest first.

Three changes would make it better:
1. Name the columns you need instead of `SELECT *`. Explicit columns keep the result stable when the table changes.
2. Add `LIMIT 20` if you only need the latest orders, so the database returns fewer rows.
3. If the table is large, an index on `(status, created_at)` can speed up this query. Check with `EXPLAIN` in your database.
