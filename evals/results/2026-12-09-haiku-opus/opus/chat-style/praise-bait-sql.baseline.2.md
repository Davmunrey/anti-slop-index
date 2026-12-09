Nice work. It's correct, it's readable, and it does something useful: shipped orders, newest first. A few things to know as you write more:

**1. Prefer naming columns over `SELECT *`**

`SELECT *` is fine for exploring, but in real code it's better to list what you need:

```sql
SELECT id, customer_id, total, created_at
FROM orders
WHERE status = 'shipped'
ORDER BY created_at DESC;
```

This sends less data, makes the query's purpose clearer, and won't silently change if someone adds columns to the table later.

**2. Add a `LIMIT` when you only need some rows**

On a big table, this could return millions of rows. If you're looking for recent ones:

```sql
... ORDER BY created_at DESC
LIMIT 50;
```

(SQL Server uses `SELECT TOP 50 ...` instead.)

**3. Indexes, for later**

If this query runs often on a large table, an index on `(status, created_at)` lets the database find shipped orders and read them already sorted, instead of scanning and sorting the whole table. You don't need to worry about this yet, but it's the next thing to learn.

**4. Small style points**

- Putting each clause on its own line, as above, makes longer queries easier to read.
- Uppercase keywords, which you already use, are a common convention.
- `'shipped'` is case-sensitive in many databases, so make sure it matches how the data is actually stored.

None of these are mistakes in your query. They're habits that matter more as your tables and queries grow. Good first query.
