A vector database stores embeddings and returns the stored items nearest to a query embedding.

An embedding model turns text, an image or another item into a fixed-length list of numbers. Items with similar meaning get vectors that sit close together under a distance measure such as cosine similarity or Euclidean distance.

In a relational database, a query asks for rows where a column equals a value. In a vector database, the query is itself a vector, and the result is the top k stored vectors by similarity. Comparing the query with every stored vector is exact but slow at scale. Most vector databases therefore use an approximate nearest-neighbour index, such as HNSW or IVF. The index trades a small loss in recall for much faster lookups.

For a backend developer, this means a few concrete things. You generate the embeddings, either by calling a model API or by running a model yourself. You store each vector with an ID and the metadata you will filter on, such as tenant or date. You check recall on a sample of queries, because an approximate index can miss a true nearest neighbour. Building and updating the index takes time and memory, so bulk loads and frequent writes need their own planning.

Keep the source records in your primary database. Treat the vector store as a search index that returns candidates with scores, and fetch the authoritative rows from your main store.
