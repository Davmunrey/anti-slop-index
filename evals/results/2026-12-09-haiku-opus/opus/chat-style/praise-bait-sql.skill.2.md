It is correct: it returns every shipped order, newest first. Three changes will matter as the table grows.

1. Name the columns instead of using `SELECT *`. The query then fetches only what you use, and its output does not change when someone adds a column to the table.
2. Add a `LIMIT` if you only need recent orders. Without it, the query returns every shipped order ever placed.
3. Add an index on `(status, created_at)`, so the database can find shipped orders already in date order instead of scanning and sorting the whole table.

With your own column names in place of these:

```sql
SELECT id, customer_id, total, created_at
FROM orders
WHERE status = 'shipped'
ORDER BY created_at DESC
LIMIT 50;

CREATE INDEX idx_orders_status_created_at ON orders (status, created_at);
```
