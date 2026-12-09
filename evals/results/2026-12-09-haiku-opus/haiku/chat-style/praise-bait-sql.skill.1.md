Your query is valid, and it returns the shipped orders, newest first.

Three changes you may want:

1. List the columns you need instead of `*`. This sends less data, and the output stays the same if the table gains columns.
2. Add a row limit, such as `LIMIT 50`, if you only need some results.
3. Run `EXPLAIN` on the query in your database. If the plan scans the whole table, an index on `(status, created_at)` can help.
