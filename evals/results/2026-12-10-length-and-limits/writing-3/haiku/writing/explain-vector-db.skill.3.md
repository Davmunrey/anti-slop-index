A vector database stores data as embeddings and finds items by similarity instead of exact match.

An embedding is a list of numbers produced by a model. Items that are close in meaning get vectors that are close in space. A sentence, an image or a product description can each become one vector.

A normal database answers "find the row where status equals open". A vector database answers "find the 10 items most similar to this query vector". You send a query, the system converts it into a vector with the same model, and it returns the nearest stored vectors with a score. The score tells you how close the match is, not whether it is correct.

Exact search compares the query with every stored vector. That is accurate but slow at scale. Most vector databases use an approximate nearest-neighbour index, such as HNSW or IVF, which trades a little recall for a large gain in speed. Tuning that trade-off is the main performance decision you will make.

Keep the embedding model and the index in step. If you change the model, every stored vector must be regenerated, because vectors from different models cannot be compared. Store the metadata with the vector too, so you can filter by tenant, date or category before or during the search. Teams often start with a vector extension in an existing store and move only when volume or latency forces the change.

You will use one when the question is "what is like this" rather than "what matches this". Search over documents, duplicate detection, recommendations and retrieval for language models are the common cases. For a table of 500 records filtered by an exact field, a vector database adds cost without benefit.

For a backend developer, the job breaks into four parts: choose the embedding model, pick the index and its settings, write the ingest path that keeps vectors current, and build the query path with filters. Each part is ordinary backend work. The new part is measuring recall, because a fast search that misses the right answer is a bug the database will not report.
