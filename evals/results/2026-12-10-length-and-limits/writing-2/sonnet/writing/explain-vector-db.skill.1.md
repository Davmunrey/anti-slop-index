A vector database stores embeddings and finds the ones closest to a query. An embedding is an array of floats, usually hundreds or thousands long, that a machine learning model produces from text, an image or other data. The model places similar items near each other, so "how do I get my money back" and "refund policy" land close together even though they share no keywords.

The query is a nearest-neighbour search: you embed the question with the same model and ask for the 10 stored vectors nearest to it.

Comparing the query with every stored vector is O(n) per query and gets slow at millions of rows, so most systems use approximate nearest-neighbour indexes. HNSW builds a layered graph that you walk toward the query. IVF clusters the vectors and searches only the clusters nearest the query. Both give up a little recall for much lower latency, and you tune that trade with parameters such as HNSW's `ef_search` or the number of IVF probes.

Closeness is measured by a metric: cosine similarity, dot product or Euclidean distance. Use the one your embedding model was trained for; its documentation says which.

Each vector is stored with an ID and metadata, and queries usually combine similarity with filters, such as the 10 nearest where `tenant_id = 42`. Filtering interacts with the index. Some systems filter after the search and can return fewer results than you asked for, so test filtered queries before you rely on them.

Memory is the usual constraint. A million 1,536-dimension float32 vectors take about 6 GB before index overhead, and HNSW graphs are usually kept in RAM.

You can start without a new service. If you already run PostgreSQL, the pgvector extension adds a vector column type and ANN indexes. A dedicated system such as Qdrant, Milvus or Pinecone makes sense when index size, query volume or filtering needs outgrow that.
