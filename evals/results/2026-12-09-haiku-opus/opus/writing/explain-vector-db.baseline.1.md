A vector database stores and searches vectors: fixed-length arrays of floats, usually produced by an embedding model. You pass text, an image or a clip of audio to the model, and it returns something like a 768- or 1,536-dimensional array. Inputs with similar meaning land close together in that space, so "reset my password" and "I can't log in" produce nearby vectors even though they share no keywords.

The core query is nearest-neighbor search: given a query vector, return the k stored vectors closest to it, measured by cosine similarity, dot product or Euclidean distance. A B-tree can't help here. There's no way to sort high-dimensional points so that "closest" becomes a range scan.

You could brute-force it: compute the distance to every row and sort. That's exact, and it's fine for tens of thousands of vectors. At millions, it's too slow. Vector databases solve this with approximate nearest neighbor (ANN) indexes:

- **HNSW** builds a layered graph in which each vector links to its neighbors. A search walks the graph greedily toward the query.
- **IVF** clusters the vectors and searches only the clusters nearest the query.
- **Product quantization** compresses vectors so more of them fit in memory, at some cost in precision.

These give up a little recall for a large gain in speed, and you tune that trade-off with parameters such as `ef_search` or the number of clusters probed.

Around the index, a vector database provides what you'd expect from any datastore: CRUD on records, metadata stored next to each vector, filtered queries ("nearest neighbors where tenant_id = 42"), persistence, replication and sharding.

Common uses are semantic search, retrieval for LLM applications (RAG), recommendations and deduplication.

You may not need a new system. Postgres with pgvector, Elasticsearch/OpenSearch and Redis all support vector indexes. Dedicated options include Pinecone, Weaviate, Qdrant and Milvus. Start with what you already run, and move only when scale or features require it.
