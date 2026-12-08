A vector database is a database built to store and search high-dimensional vectors, which are arrays of floating-point numbers, usually a few hundred to a few thousand values long.

These vectors typically come from embedding models. You pass text, an image, or audio through a model, and it returns a vector that captures the meaning of the input. Items with similar meaning end up close together in vector space. "Cancel my subscription" and "how do I stop being billed" produce vectors that sit near each other, even though they share almost no words.

A traditional database is good at exact lookups: find the row where `id = 42` or `status = 'active'`. A vector database answers a different question: given this query vector, which stored vectors are closest to it? Closeness is measured with a distance metric such as cosine similarity, dot product, or Euclidean distance.

Comparing a query against every stored vector works for small datasets but gets slow at millions or billions of rows. So vector databases use approximate nearest neighbor (ANN) indexes, such as HNSW (a layered graph structure) or IVF (clustering vectors into buckets). These trade a small amount of accuracy for large speed gains, so a query returns in milliseconds instead of scanning everything.

In practice, you will use one for:

- **Semantic search:** finding documents by meaning, not keywords.
- **Retrieval-augmented generation (RAG):** fetching relevant context to give to an LLM.
- **Recommendations:** finding similar products, songs, or users.
- **Deduplication and anomaly detection.**

Most systems also store metadata next to each vector, so you can filter results, for example "nearest documents where `tenant_id = 7`".

Options include dedicated systems like Pinecone, Weaviate, Qdrant, and Milvus, and extensions to existing databases such as pgvector for PostgreSQL. If you already run Postgres and have a modest dataset, pgvector is often the simplest place to start.
