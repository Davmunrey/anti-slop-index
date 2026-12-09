A vector database stores embeddings and returns the stored items closest to a query vector. You send a vector, and it returns the nearest matches with their metadata.

If you have used a relational database, the main change is the query. SQL matches rows by exact values or ranges. A vector query asks which stored items are most similar to this one, using a distance measure such as cosine similarity or Euclidean distance. The result is a ranked list, not a set of rows that satisfy a condition.

The embeddings come from a model. Your code sends text, an image or another input to an embedding model, which returns a fixed-length array of floats. Items with similar meaning land near each other in that space. The database does not understand the content. It compares numbers.

Exact search compares the query against every stored vector. That is accurate and slow at scale. Many vector databases use approximate nearest-neighbour indexes, such as HNSW or IVF, which trade some accuracy for speed. Measure the recall your application needs before you choose an index setting.

Filters are a common requirement. A query often asks for similar items within one tenant or after one date. Most systems let you store metadata with each vector and filter during the search, but the way they combine filters with approximate search differs between products.

Use a vector database when the question is "what is like this": semantic search, recommendations, or retrieval for a language model. Keep your relational database for exact lookups, joins and transactions. For small workloads, a Postgres extension such as pgvector may be enough, so you do not need a second system.
