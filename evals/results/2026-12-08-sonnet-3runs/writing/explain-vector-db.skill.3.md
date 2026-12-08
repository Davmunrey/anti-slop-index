A vector database stores arrays of floating-point numbers, called embeddings, and finds the ones closest to a query array. It is what you use when "find similar" cannot be expressed as a WHERE clause.

An embedding model turns a piece of data, such as a paragraph, an image or a product listing, into a vector, commonly a few hundred to a few thousand dimensions. The model is trained so that items with similar meaning end up near each other in that space. You store each vector next to an ID and some metadata. At query time you embed the query text with the same model and ask the database for the k nearest vectors. The result is a ranked list of IDs, which you use to fetch the original records.

Closeness is measured with a distance function, usually cosine similarity, dot product or Euclidean distance. The naive approach compares the query against every stored vector, which is O(n) per query and gets slow beyond a few hundred thousand rows. Vector databases avoid this with approximate nearest neighbour indexes. HNSW builds a layered graph and walks it toward the query. IVF clusters the vectors and searches only the nearest clusters. Both trade a small loss of recall for a large gain in speed, and you tune that trade with index parameters.

Most systems also let you filter on metadata, for example "only documents from this tenant, newer than this date". Filtering combined with approximate search is one of the harder parts to get right, so check how a given product does it.

The common use is retrieval for LLM applications: embed your documents, retrieve the nearest chunks for a question, and put them in the prompt. It also serves semantic search, recommendations and deduplication.

You may not need a separate system. If you already run Postgres, the pgvector extension adds a vector column type and HNSW and IVF indexes. For a modest corpus that is often enough, and it keeps your vectors transactionally consistent with the rest of your data.
