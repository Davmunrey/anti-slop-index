A vector database stores embeddings, which are arrays of numbers produced by a model, and retrieves records by similarity rather than exact match. You give it a query vector, and it returns the stored vectors closest to it under a distance measure such as cosine similarity or Euclidean distance.

For a backend developer, the mental model is an index over high-dimensional points. A relational database answers WHERE category = 'shoes'. A vector database answers which stored items are nearest to this vector. The search is approximate. Exact nearest-neighbour search over millions of vectors is too slow for a request path, so the system uses an approximate index such as HNSW or IVF. You trade a small amount of recall for a large gain in latency.

Each record usually has three parts: the vector, an ID and metadata. The vector drives the search. The metadata lets you filter, for example to one tenant or to documents newer than a date. Systems differ in when they apply the filter, and that choice affects both speed and result quality, so test it against your own queries.

The vectors come from an embedding model. Vectors from different models are not comparable, so documents and queries must use the same model and version. Changing the model means re-embedding the whole corpus.

Typical uses are semantic search, retrieval for retrieval-augmented generation, recommendations and deduplication. In each, the database is one component. The embedding model, the chunking strategy and the ranking step decide most of the quality.

Treat the index as derived data. Keep the source of truth in your primary store, sync changes into the vector store, and rebuild the index from the source when needed. Measure build time, memory use and query latency at your own scale, since results vary widely between systems and workloads.
