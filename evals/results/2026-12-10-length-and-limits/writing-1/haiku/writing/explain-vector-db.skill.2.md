A vector database stores vectors and finds the stored ones closest to a query vector. A vector is a list of numbers that an embedding model produces from a piece of text, an image or another object. Items with similar meaning get vectors that sit close together in that space.

You write to it the way you would write to any store. Each record has an ID, the vector, and usually metadata such as a document title, a tenant ID or a timestamp. You read from it with a query vector and ask for the k nearest records, optionally filtered on metadata.

The hard part is the search. Comparing the query against every stored vector is exact and simple, and it works for small collections. At larger sizes it gets slow, so vector databases use approximate nearest-neighbour indexes such as HNSW or IVF. These trade some recall for speed. You set the trade-off through index parameters, and you should measure recall against an exact search on a sample of your own data before you trust the results.

Three details cause most of the trouble in practice. The distance metric (cosine, dot product or Euclidean) must match the one the embedding model's documentation specifies. Writes and queries must use the same embedding model, so changing models means re-embedding everything. Updates and deletes can cost more than they do in a relational table, depending on the index.

Keep your primary database as the source of truth. The vector store holds the embeddings and the IDs needed to load the full records from it.
