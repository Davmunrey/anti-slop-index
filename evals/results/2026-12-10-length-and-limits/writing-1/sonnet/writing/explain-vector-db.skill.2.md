A vector database stores embeddings and finds the ones closest to a query. An embedding is a fixed-length array of floats that a model produces from text, an image or other data, usually with a few hundred to a few thousand dimensions. Items with similar meaning end up close together, and closeness is measured with cosine similarity, dot product or Euclidean distance.

You store each vector with an ID and metadata. To query, you embed the search input with the same model and ask for the k nearest vectors. Where a B-tree index answers "which rows equal or fall within this range", a vector index answers "which rows are most similar to this one".

Exact search compares the query against every stored vector, which costs O(n) per query and gets slow at millions of vectors. Databases therefore build approximate nearest-neighbor indexes. HNSW keeps a layered graph and walks it toward the query. IVF clusters the vectors and searches only the nearest clusters. Both trade recall for speed: a query can miss a true neighbor, and parameters such as HNSW's ef_search set the balance. Most indexes live in memory, so memory use grows with vector count times dimensions.

Metadata filtering is the hard part in practice. A query such as "nearest documents for tenant 42" can filter before the vector search, which may hurt recall or speed, or after, which may return fewer than k results. Check how a product handles it.

Common uses are semantic search, retrieval for LLM applications, recommendations and near-duplicate detection. Upserts, deletes and persistence work as in any database. Dedicated systems include Qdrant, Milvus and Pinecone, and pgvector adds vector columns and indexes to Postgres. If you already run Postgres and your dataset is modest, pgvector avoids operating a new system.
