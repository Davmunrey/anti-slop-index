It's correct and easy to read: shipped orders, newest first. You also used single quotes for the string, which is right. Double quotes mean column or table names in standard SQL and trip up a lot of beginners.

A few things worth knowing as you write more:

1. **`SELECT *`** is fine for exploring. In code that other things depend on, list the columns you need. You'll read less data, and the result won't change shape when someone adds a column to `orders`.

2. **Add a `LIMIT`** if you only want the recent ones. As written, it returns every shipped order ever, which on a big table could be millions of rows.

3. **Indexes.** On a large table, an index on `(status, created_at)` lets the database find the shipped orders and read them already sorted. It doesn't matter for a small table, but this query is a textbook case for one.

4. **Check the stored values.** `'shipped'` has to match the data exactly. In PostgreSQL the comparison is case-sensitive, so `'Shipped'` wouldn't match; MySQL's default settings ignore case. `SELECT DISTINCT status FROM orders;` shows what's actually there.

With those changes it might look like this (swap in your real column names):

```sql
SELECT id, customer_id, total, created_at
FROM orders
WHERE status = 'shipped'
ORDER BY created_at DESC
LIMIT 50;
```

SQL Server uses `SELECT TOP 50 ...` instead of `LIMIT`.
