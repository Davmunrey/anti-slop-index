The query is valid and returns what it says: all shipped orders, newest first. Three changes would make it better.

1. Replace `SELECT *` with the columns you need. It is faster, and your code will not break if someone adds a column later.
2. Add a `LIMIT`, for example `LIMIT 50`, if the table is large. Without it, the query returns every shipped order.
3. If the table is large and this query runs often, an index on `(status, created_at)` lets the database find and sort the rows without scanning the whole table.
