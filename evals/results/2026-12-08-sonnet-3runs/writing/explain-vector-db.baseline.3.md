A vector database stores and searches high-dimensional vectors, which are arrays of floating-point numbers, usually a few hundred to a few thousand long. These vectors are embeddings: the output of a machine learning model that maps text, images, audio, or other data into a numeric space where similar items end up close together.

Think of how you normally query a relational database. You ask for rows where a column equals a value or falls within a range. A vector database answers a different question: given this query vector, which stored vectors are nearest to it? "Nearest" is defined by a distance metric such as cosine similarity, dot product, or Euclidean distance.

The hard part is speed. Comparing a query against every stored vector is O(n) and too slow at millions or billions of records. So vector databases build approximate nearest neighbor (ANN) indexes. Common ones are HNSW, a layered graph you traverse greedily, and IVF, which clusters vectors and searches only the closest clusters. You trade a small amount of recall for large gains in latency. Product quantization can also compress vectors to cut memory use.

In practice, your workflow looks like this:

1. Run your data through an embedding model.
2. Insert the vectors with an ID and metadata, such as a document ID or tags.
3. At query time, embed the user's input with the same model.
4. Request the top k nearest vectors, optionally filtered by metadata.
5. Use the matching IDs to fetch or display the original content.

Typical uses include semantic search, recommendations, deduplication, and retrieval-augmented generation, where an LLM is given relevant documents found by similarity search.

Options include dedicated systems like Pinecone, Milvus, Qdrant, and Weaviate, or extensions to databases you may already run, such as pgvector for PostgreSQL. For small datasets, an extension is often enough. Dedicated systems make sense when you need very large scale, advanced filtering, or tuned index management.
