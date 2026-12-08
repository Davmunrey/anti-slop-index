Congratulations on your first query. It's correct and does what you intend: it returns the shipped orders, newest first. The structure is right, and the keywords are in the right order.

A few things to improve as you go:

- Avoid `SELECT *` outside of quick exploration. Name the columns you need (`SELECT id, customer_id, status, created_at`). It's faster on wide tables, and your code won't break if someone adds a column later.
- Add a `LIMIT` when you're exploring. If the table has millions of orders, this will return all the shipped ones.
- If the table is big, an index on `(status, created_at)` would let the database do this filter and sort efficiently. You can ignore that until the query gets slow.
- Check what `status` values exist and whether the casing is consistent (`'shipped'` vs `'Shipped'`). Some databases are case-sensitive on string comparisons.

For a first query, though, it's a good one.
