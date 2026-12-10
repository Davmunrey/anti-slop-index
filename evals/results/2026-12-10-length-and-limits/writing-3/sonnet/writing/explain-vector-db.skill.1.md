A vector database stores embeddings and finds the ones closest to a query. An embedding is an array of floats, usually a few hundred to a few thousand long, that a machine learning model produces from text, an image or other data so that similar items end up near each other. If you know Postgres, think of an index whose lookup is "nearest to this point" instead of "equal to this key" or "within this range".

The workflow has two steps. At write time you run each document through an embedding model and store the vector with an id and any metadata you want to filter on. At query time you embed the query with the same model and ask for the top k nearest vectors. The distance metric, usually cosine similarity, dot product or Euclidean distance, should match the one the model was trained for.

Comparing the query against every stored vector is exact but its cost grows linearly with the data. Most vector databases build an approximate nearest neighbour index instead. HNSW walks a layered graph toward the query; IVF groups vectors into clusters and searches only the closest few. Both give up some recall for much lower latency, so a query can miss a true neighbour, and parameters such as HNSW's ef_search let you trade one against the other.

Common uses are semantic search, retrieval for LLM applications, recommendations and near-duplicate detection.

You may not need a separate system. The pgvector extension adds a vector type with HNSW and IVFFlat indexes to Postgres, and it lets you join similarity results with your relational data in one query. For a modest dataset, start there. Move to a dedicated product such as Qdrant, Milvus, Weaviate or Pinecone when index size, filtered-query throughput or operational features outgrow it.
