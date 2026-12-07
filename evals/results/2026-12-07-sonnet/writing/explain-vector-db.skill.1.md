A vector database stores arrays of floats and answers one kind of query: given a query vector, return the stored vectors closest to it.

The vectors are usually embeddings. A model (a text encoder, an image encoder) maps each item to a fixed-length array, commonly a few hundred to a few thousand dimensions, so that items with similar meaning end up near each other. You embed your documents at write time, store each vector next to an id and some metadata, and at query time embed the user's query with the same model and ask for the nearest neighbours. That is how "how do I reset my password" finds a help article titled "Recovering account access" even though they share no keywords.

"Closest" is defined by a distance function: cosine similarity, dot product or Euclidean distance. You pick it to match how the embedding model was trained.

Exact nearest-neighbour search compares the query against every row, which is O(n) per query and gets slow in the millions. So most systems use approximate indexes. HNSW builds a layered graph and walks it toward the query. IVF clusters the vectors and searches only the few clusters nearest the query. Both trade some recall for speed, and you tune that with parameters such as the HNSW search width or the number of IVF clusters probed. Expect to measure recall against a brute-force baseline on your own data.

The part that surprises people in production is filtering. A query like "nearest documents where tenant_id = 42 and published = true" interacts with the index, and filtering before, during or after the graph search gives different latency and recall. Check how your engine handles it.

You do not always need a separate system. pgvector adds a vector column type and HNSW and IVF indexes to Postgres, which keeps your vectors and relational data in one transaction. Dedicated databases such as Qdrant, Milvus and Pinecone make more sense when the collection or query load outgrows that.
