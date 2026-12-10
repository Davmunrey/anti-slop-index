A vector database stores embeddings, which are arrays of floating-point numbers produced by a machine learning model, and finds the stored vectors closest to a query vector. A relational database answers "which rows match this condition"; a vector database answers "which items are most similar to this one".

At write time, you pass each document through an embedding model and store the vector with an id and metadata. At query time, you embed the query with the same model and ask for the k nearest vectors under a distance metric such as cosine similarity or Euclidean distance. Similar meanings land near each other, so a search for "cheap flights" can return a page titled "budget airfare" that shares no keywords with it.

Exact search compares the query to every vector and slows down as the collection grows. Most systems build an approximate index instead, such as HNSW, a graph you walk toward the query, or IVF, which searches only some clusters. You give up a little recall for lower latency, and index parameters tune that trade.

Queries usually carry a filter too, such as the nearest vectors where tenant_id = 7. Databases differ in whether they filter before, during or after the vector search, which changes both speed and result quality.

Embeddings come from a model, so changing models means re-embedding everything, because vectors from different models are not comparable. Vectors are also large: each one is an array of hundreds or thousands of floats, so memory use drives hosting cost.

Typical uses are semantic search, recommendations, deduplication and retrieval for LLM applications, where relevant passages are fetched and added to the prompt. For a small dataset, Postgres with the pgvector extension may be enough. Choose a dedicated system when you need very large collections, high query rates or index types your main database lacks.
