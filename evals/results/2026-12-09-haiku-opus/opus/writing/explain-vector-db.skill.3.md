A vector database stores embeddings, which are arrays of floats, and answers one main query: given a vector, return the k stored vectors closest to it.

The embeddings come from a model. You send a piece of text, an image or a product record to an embedding model and get back a fixed-length vector, usually a few hundred to a few thousand dimensions. The model is trained so that inputs with similar meaning end up near each other. "Reset my password" and "I can't log in" land close together even though they share no words. Closeness is measured with cosine similarity, dot product or Euclidean distance, and you use whichever one the embedding model was trained for.

The usual application is semantic search, including retrieval-augmented generation (RAG), where you look up the passages closest to a user's question and pass them to an LLM as context.

Finding the exact k nearest neighbours means comparing the query with every stored vector. That's a full scan with a distance calculation per row, and it gets too slow at millions of rows. Vector databases build approximate nearest neighbour (ANN) indexes instead. HNSW is a layered graph in which each vector links to some of its neighbours, and a search walks the graph greedily toward the query. IVF clusters the vectors and searches only the clusters nearest the query. Both can miss some true neighbours, and both expose parameters that trade recall against speed and memory.

Around the index you get ordinary database features: inserts, deletes, and metadata stored with each vector. Filtering is where implementations differ. A query like "nearest 10 documents where tenant_id = 42" can filter before the ANN search, after it, or during it, and filtering afterwards can return fewer than 10 results.

You may not need a new system. pgvector adds a vector column type and HNSW and IVFFlat indexes to Postgres, and Elasticsearch, OpenSearch and Redis support vector search. Dedicated databases such as Qdrant, Milvus, Weaviate and Pinecone are built around the vector index, and they are the option to look at when your collection or query load outgrows the database you already run.
