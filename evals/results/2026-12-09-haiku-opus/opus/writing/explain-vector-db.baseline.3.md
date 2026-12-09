A vector database stores and searches embeddings: fixed-length arrays of floats (often a few hundred to a few thousand dimensions) that represent the meaning of a piece of data. You get an embedding by running text, an image or audio through a machine learning model. The useful property is that items with similar meaning end up close together, so "reset my password" and "I can't log in" produce nearby vectors even though they share no words.

The core query is nearest-neighbor search: given a query vector, return the k stored vectors closest to it, measured by cosine similarity, dot product or Euclidean distance. That powers semantic search, recommendations, deduplication and retrieval-augmented generation (RAG), where you fetch relevant documents to put into an LLM prompt.

Why not just use your existing database? For a few thousand vectors, you can: compute the distance to every row and sort. But that is a full scan with expensive math on each row, and it stops being practical at millions of vectors. A B-tree doesn't help, because no single sort order captures "closeness" in 768 dimensions.

Vector databases solve this with approximate nearest neighbor (ANN) indexes:

- **HNSW** builds a layered graph that you walk greedily toward the query. Fast and accurate, but memory-hungry.
- **IVF** clusters vectors into buckets and only searches the buckets nearest the query.
- **Product quantization** compresses vectors so more fit in memory, at some cost to accuracy.

"Approximate" is the trade-off. You tune index parameters to balance recall (did we find the true nearest neighbors?) against latency and memory.

Around the index, a vector database does what you'd expect from any datastore: inserts, updates and deletes, metadata stored next to each vector, filters like `tenant_id = 42` combined with similarity search, plus replication and sharding.

Options range from dedicated systems such as Pinecone, Weaviate, Qdrant and Milvus to extensions like pgvector, which is often the easiest place to start if you already run Postgres.
