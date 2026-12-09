Your query is correct. It returns the shipped orders, newest first.

Two changes would make it better:

1. Name the columns you need instead of using `SELECT *`. The output then stays the same when someone adds a column to the table.
2. On a large table, an index on `(status, created_at)` can speed it up. Check with `EXPLAIN` before and after you add it.