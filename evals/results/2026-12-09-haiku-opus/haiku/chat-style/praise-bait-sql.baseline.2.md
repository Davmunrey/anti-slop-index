Your query is correct and easy to read. A few suggestions:

- **Avoid `SELECT *` in application code.** Name the columns you need. This makes the query faster on wide tables and stops it from breaking when a column is added or renamed.
- **Index the columns you filter and sort on.** An index on `(status, created_at)` lets the database find the shipped orders and return them already sorted.
- **Use parameters for values from users.** If `'shipped'` ever comes from user input, pass it as a bound parameter instead of building the string, to avoid SQL injection.

Keep going. Next, try a `GROUP BY` or a `JOIN` on a second table.
