A vector database stores embeddings, which are fixed-length arrays of floats that a model produces from text, images or other data, and returns the stored vectors closest to a query vector.

A relational database answers "which rows have status = 'paid'". A vector database answers "which items are most similar to this one". You run the query text through the same embedding model that produced the stored vectors, then ask for the k nearest neighbours under a distance measure such as cosine similarity, dot product or Euclidean distance.

Exact search compares the query with every vector, so cost grows linearly with row count and gets slow at millions of rows. Vector databases build approximate nearest-neighbour indexes instead. HNSW builds a layered graph and walks it toward the query. IVF splits the space into clusters and searches only the few nearest to the query. Both give up some recall for speed, and you tune that trade with parameters such as search width or the number of clusters probed.

A record usually holds an ID, the vector and a metadata payload. Queries often combine similarity with filters, for example `tenant_id = 42` or a date range. Products differ in how well they filter alongside the index, so test with the filters you will use.

Three practical points. Every vector must come from the same model, so changing models means re-embedding all your data. Dimension count drives memory use, since each vector stores one float per dimension. Common uses are semantic search, retrieval for LLM applications and duplicate detection.

If you already run Postgres, try the pgvector extension first. It adds a vector type and ANN indexes, and for a modest dataset it may be enough. Move to a dedicated system when index size, query volume or filtering needs outgrow it.
