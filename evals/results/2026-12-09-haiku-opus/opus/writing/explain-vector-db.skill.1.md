A vector database stores vectors, which are fixed-length arrays of floats, and answers one main query: given a query vector, return the k stored vectors nearest to it. Backend teams use it for semantic search, retrieval for LLM prompts, recommendations and duplicate detection.

The vectors usually come from an embedding model. You send it a piece of text, an image or a product record, and it returns an array of a few hundred to a few thousand floats. The model is trained so that inputs with similar meaning get vectors that sit close together. "Reset my password" and "I can't log in" end up near each other even though they share no words. A `LIKE` query or a full-text index would not match them.

Closeness is measured with cosine distance, dot product or Euclidean (L2) distance. Use the one your embedding model's documentation recommends.

Exact nearest-neighbour search compares the query with every stored vector, which is a full scan on every request. Vector databases avoid that with approximate nearest neighbour (ANN) indexes. HNSW builds a layered graph and walks it from coarse to fine. IVF groups the vectors into clusters and searches only the clusters closest to the query. Both return most of the true nearest neighbours, not always all of them, and you tune the balance between recall and latency with index parameters.

Around that index sits the usual datastore work: inserts, updates and deletes, metadata stored next to each vector, metadata filters combined with the similarity search, persistence and replication.

In Postgres, the pgvector extension adds a `vector` column type, distance operators, and HNSW and IVFFlat indexes:

```sql
SELECT id, title
FROM documents
WHERE tenant_id = 42
ORDER BY embedding <=> $1   -- cosine distance to the query vector
LIMIT 10;
```

Dedicated systems such as Qdrant, Milvus, Weaviate and Pinecone run the same kind of index as a separate service. If you already run Postgres, try pgvector first, and move to a dedicated system when index memory, build time or query latency becomes the limit.
