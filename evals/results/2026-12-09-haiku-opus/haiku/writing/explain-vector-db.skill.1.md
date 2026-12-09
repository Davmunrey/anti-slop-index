A vector database stores embeddings, the lists of numbers a model produces to represent a piece of text, an image or another item. Its main query is "which stored vectors are closest to this one?" rather than "which rows have this value?"

Closeness is measured with a distance or similarity function. Cosine similarity and dot product are common for text embeddings, and Euclidean distance is also used. The choice must match how the embedding model was trained, so check the model's documentation.

Exact search compares the query with every stored vector. That is accurate and slow once the collection is large. Vector databases therefore build an approximate index, such as HNSW (a layered graph of neighbours) or IVF (clusters of vectors). The index returns close results quickly, and you tune it to trade recall for latency. Recall is the share of true nearest neighbours that the search returns.

For a backend developer, the practical differences are these. Results are approximate, so tests must allow for that. Index memory grows with the collection and often works best when it fits in RAM. Updates and deletes behave differently depending on the index type. Filters on metadata, such as tenant ID or date, can cut recall if they are applied badly, so check how the database combines filtering with vector search.

Typical uses are semantic search over documents, retrieval for a language model, similar-item recommendations and duplicate detection. A vector database does not replace your transactional store. Keep the source records in Postgres or another system of record, store the vector and an ID, and join back on the ID after the search.
