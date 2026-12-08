A vector database stores and searches high-dimensional vectors, which are arrays of floating-point numbers that represent the meaning of some piece of data. Instead of asking "which rows match this exact value?", you ask "which items are most similar to this one?"

**How it works**

You start with an embedding model. You pass it text, an image, or audio, and it returns a vector, often with 384 to 1536 dimensions. Items with similar meaning end up close together in that space. "Cheap flights to Rome" and "budget airfare to Italy" produce vectors that are near each other, even though they share almost no keywords.

The database stores these vectors alongside an ID and optional metadata. To query, you embed the search input with the same model and ask for the k nearest neighbors, using a distance measure such as cosine similarity, dot product, or Euclidean distance.

**Why not just use SQL?**

A brute-force scan compares the query to every stored vector. That is O(n) per query and gets slow at millions of rows. Vector databases use approximate nearest neighbor (ANN) indexes such as HNSW, IVF, or product quantization. These trade a small amount of recall for a large gain in speed, so queries can return in milliseconds. You tune the trade-off with parameters like index size, search depth, and number of probes.

**What you get beyond the index**

Most products add metadata filtering (for example, "nearest neighbors where tenant_id = 42"), hybrid search that combines keyword and vector scores, replication, and persistence. Some are standalone systems, such as Pinecone, Qdrant, Weaviate, and Milvus. Others are extensions to databases you may already run, such as pgvector for PostgreSQL.

**Typical uses**

Semantic search, recommendations, duplicate detection, and retrieval-augmented generation, where you fetch relevant documents to give to a language model as context.

**Practical advice**

If your dataset is small, or you already use Postgres, start with pgvector. Move to a dedicated system when scale, latency, or filtering needs demand it.
