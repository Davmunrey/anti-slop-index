It is correct: it returns every shipped order, newest first. Three changes for when it runs against real data:

1. List the columns you need instead of `*`. You fetch less data, and the result does not change shape when someone adds a column to the table.
2. Add `LIMIT 50` (or `TOP 50` in SQL Server) if you only need the most recent orders. Without it, the query returns every shipped order ever recorded.
3. On a large table, an index on `(status, created_at)` lets the database find and sort these rows without scanning the whole table.
