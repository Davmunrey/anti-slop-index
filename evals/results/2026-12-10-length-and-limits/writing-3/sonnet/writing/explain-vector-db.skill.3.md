A vector database stores embeddings, which are arrays of floating-point numbers, and answers one query well: given a vector, return the stored vectors closest to it.

An embedding model turns text, an image or other input into a vector so that similar inputs land near each other. A search for "refund policy" can then find a document titled "returning an order" although the two share no keywords. You embed your documents once, store each vector with an ID and metadata, and embed every incoming query with the same model.

The hard part is speed. Comparing a query against every stored vector is an exact search whose cost grows linearly with the data, so vector databases build approximate nearest-neighbour indexes. HNSW builds a layered graph and walks it toward the query. IVF clusters the vectors and searches only the nearest clusters. Product quantization compresses vectors to save memory. Each gives up a little recall for speed or memory, and you tune that trade with parameters such as how many candidates are examined per query.

You also choose a distance metric: cosine similarity, dot product or Euclidean distance. Use the one your embedding model was trained for.

Around the index you get what any datastore provides: inserts, deletes, persistence, replication and metadata filtering, for example only documents belonging to one tenant. Filtering combined with vector search is the feature to test before you pick a product.

You may not need a separate system. pgvector adds a vector type with HNSW and IVF indexes to Postgres, which fits moderate collections kept beside your existing tables. Qdrant, Milvus and Pinecone are dedicated options for when scale or filtering outgrows that.

A common use is retrieval for LLM applications: embed the question, fetch the closest chunks of your documents, and put them in the prompt.
