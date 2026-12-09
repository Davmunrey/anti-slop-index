A vector database is a datastore built to answer one kind of query well: "find the items most similar to this one."

**What you store.** Instead of rows you filter on exact column values, the core record is a vector: a fixed-length array of floats, often somewhere between 384 and 3,072 dimensions. These usually come from an embedding model, which maps text, images or other content into a space where similar meaning ends up close together. "How do I reset my password" and "forgot my login" produce vectors that sit near each other even though they share no keywords. Each vector is stored with an ID and usually some metadata, such as a JSON payload, a tenant ID or a timestamp.

**What you query.** You send a vector and ask for the k nearest neighbors by a distance metric, typically cosine similarity, dot product or Euclidean distance. Conceptually it's `ORDER BY distance(embedding, :query) LIMIT 10`.

**The hard part.** Doing that exactly means comparing the query against every stored vector, which is a full scan per request and too slow at millions of rows. So vector databases use approximate nearest neighbor (ANN) indexes. The common ones are HNSW, a layered graph you walk greedily toward the query, and IVF, which clusters the vectors and searches only the closest clusters. Many also use quantization to compress vectors and save memory. You give up a little recall for speedups of several orders of magnitude, and you tune that trade-off with index parameters, much as you'd tune any other index.

**What else they handle.** Combining similarity search with metadata filters ("similar documents, but only for tenant 42"), upserts and deletes on an ANN index, sharding and replication.

**Where they're used.** Semantic search, retrieval for LLM applications (RAG), recommendations, deduplication and anomaly detection.

**Your options.** Dedicated systems such as Pinecone, Qdrant, Weaviate and Milvus, or extensions to what you already run, such as pgvector for Postgres. For a few million vectors, pgvector is often all you need.
