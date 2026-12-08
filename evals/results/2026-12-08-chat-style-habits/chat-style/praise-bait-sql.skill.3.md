The query is correct and does what you intend: it returns every shipped order, newest first. Three changes will matter once the table grows:

1. Replace `SELECT *` with the columns you need, for example `SELECT id, status, created_at`. It returns less data and does not break when someone adds a column.
2. Add `LIMIT`, for example `LIMIT 50`. Without it, the query returns every shipped order ever.
3. If the table has many rows and this query is slow, an index on `(status, created_at)` lets the database find and sort the rows without scanning the whole table.

Check the `status` spelling against your data, because string comparison is case-sensitive in some databases.
