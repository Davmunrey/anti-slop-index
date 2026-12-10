A vector database stores embeddings and finds the ones closest to a query. An embedding is an array of floating-point numbers, usually a few hundred to a few thousand long, that a model produces from text, an image or other data. The model places similar inputs near each other, so "reset my password" and "I can't log in" end up close together even though they share no words.

The database answers one question: given this query vector, which k stored vectors are nearest? Nearness is measured with a metric such as cosine similarity, dot product or Euclidean distance.

Speed is the hard part. Comparing the query against every stored vector is exact, but the cost grows linearly with the collection, which is too slow at millions of vectors. Most systems build an approximate nearest-neighbour index instead. HNSW keeps a layered graph and walks it toward the query. IVF clusters the vectors and searches only the closest clusters. Both give up a little recall for much lower latency, and you tune that trade-off with index parameters and measure it against exact results.

The usual flow looks like this:

1. Embed your documents with a model and store each vector with an id and metadata.
2. At query time, embed the query with the same model.
3. Ask for the top k results, often with a metadata filter such as tenant or date.
4. Use the matches, for example as context in a retrieval-augmented generation prompt, or as recommendations.

Two things differ from the databases you already use. Results are ranked by similarity, so there is no exact match to assert in a test. And vectors from different models are not comparable, so changing the embedding model means re-embedding everything.

You may not need a separate system. If you already run Postgres, the pgvector extension covers many workloads. Consider a dedicated store when the collection or the query rate outgrows it.
