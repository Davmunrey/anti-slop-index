A vector database stores embeddings, which are fixed-length arrays of floats, and answers one main query: given a vector, return the k stored vectors closest to it.

The embeddings come from a model. You send it a piece of text or an image and it returns the array. The model is trained so that inputs with similar meaning produce vectors that are close together, measured by cosine similarity, dot product or Euclidean distance. "How do I reset my password" and "I can't log in" end up near each other although they share no words. That is what lets you search by meaning instead of by keyword.

You could store embeddings in an ordinary table and compute the distance to every row on each query. That gives exact results, but it is a full scan on every query, and it gets slow once you have millions of rows.

A vector database builds an approximate nearest neighbour (ANN) index instead. The two common types are HNSW, a layered graph that the search walks from coarse to fine, and IVF, which groups vectors into clusters and searches only the clusters nearest the query. Both give up some recall for speed: a query can miss a few true nearest neighbours, and the index parameters let you choose how much accuracy to trade.

Around the index you get normal database features: inserts, updates and deletes, metadata stored with each vector, and filters such as `tenant_id = 42` applied alongside the similarity search. Systems differ in how they combine a filter with an ANN search, and with a restrictive filter some return fewer than k results.

A common use is retrieval for LLM applications: embed the user's question, fetch the nearest document chunks, and pass them to the model as context.

If you already run Postgres, the pgvector extension adds a `vector` column type plus HNSW and IVFFlat indexes, and a query looks like this:

```sql
SELECT id, body
FROM chunks
ORDER BY embedding <=> $1
LIMIT 10;
```

A dedicated vector database is worth evaluating when the data or query load outgrows what one Postgres instance handles well.
