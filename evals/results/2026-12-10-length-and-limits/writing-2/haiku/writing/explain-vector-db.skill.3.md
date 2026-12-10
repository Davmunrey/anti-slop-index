A vector database stores embeddings and finds the ones closest to a query vector.

An embedding is a fixed-length list of floating-point numbers produced by a model. Text, images and audio can each be turned into one. Two items that are similar in meaning get vectors that point in similar directions, so "closeness" is measured with a distance or similarity function such as cosine similarity, dot product or Euclidean distance.

A relational database answers "which rows have this value". A vector database answers "which stored items are nearest to this one". The query is a vector, and the result is the top k items by similarity.

Exact nearest-neighbour search compares the query with every stored vector. That is correct but slow once the collection is large. Most vector databases therefore build an approximate index, such as HNSW (a layered graph of links between vectors) or IVF (vectors grouped into clusters). The index trades a small loss in recall for a large gain in speed. You can tune that trade-off, and you should measure recall on your own data before you choose settings.

Each stored vector usually carries metadata: an ID, a source document, a timestamp, a tenant. Good systems let you filter on that metadata during the search, so a query can ask for the nearest documents from one customer. Filtering before or during the search, rather than after, matters for both correctness and latency.

Use a vector database when the question is "what is like this". Keep using your relational or document store for exact lookups and transactions. Many systems store both: the vector index returns candidate IDs, and the primary database returns the full records.
