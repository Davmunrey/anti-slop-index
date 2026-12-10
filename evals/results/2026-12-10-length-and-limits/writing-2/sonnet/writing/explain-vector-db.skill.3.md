A vector database stores vectors, which are fixed-length arrays of floats, and finds the ones closest to a query vector. A query asks for the ten nearest neighbours of a point, where a relational query matches on equality or ranges.

The vectors come from an embedding model. You pass text, an image or a record through the model and get back an array, typically hundreds to a few thousand dimensions long. The model is trained so that similar inputs land near each other. "How do I reset my password" and "forgot my login" share almost no words, but their vectors sit close together, so a nearest-neighbour query can find one from the other. A keyword index cannot do that.

Exact search compares the query against every stored vector, which costs O(n) per query and gets slow as the collection grows. Vector databases build approximate nearest-neighbour indexes instead. HNSW builds a layered graph and walks it toward the query. IVF clusters the vectors and searches only the nearest clusters. Both give up a little recall for much lower latency, and you tune that trade with parameters such as how many candidates to explore per query.

You choose a distance metric, usually cosine similarity, dot product or Euclidean distance, and it should match the one the embedding model was trained with. Mixing metrics gives you rankings that look plausible and are wrong.

Around the index you need what any database provides: metadata filtering such as "only this tenant's documents", updates and deletes, persistence and replication. Dedicated products include Pinecone, Milvus and Qdrant, and Postgres has the pgvector extension. If your data already lives in Postgres and the collection is modest, start with pgvector.
