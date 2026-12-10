A vector database stores vectors, which are lists of numbers, and finds the stored items closest to a query vector. You will meet vectors as embeddings: a model turns a piece of text, an image or a product into a fixed-length array of floats, so that similar items get similar arrays.

A relational database answers by exact match. `WHERE status = 'paid'` returns the rows that equal the value. A vector database answers "what is most like this?" It takes a query vector, scores it against stored vectors with a distance or similarity measure, and returns the top k results. Common measures are cosine similarity, dot product and Euclidean distance. The measure must match how the embedding model was trained, or the results look plausible and are wrong.

Comparing the query with every stored vector works for small sets. At large sizes it is too slow, so the database builds an index. Approximate nearest-neighbour indexes such as HNSW or IVF trade a little recall for much lower latency. The trade-off is set by parameters, and you should measure recall on your own data rather than trust a default.

Most products also filter on metadata such as tenant, date or language. How the filter interacts with the index affects both speed and whether you get k results back.

The practical work is to choose an embedding model, store each vector with its ID and metadata, pick a distance measure, build an index, and check recall and latency with real queries. Keep your relational database for the records themselves. The vector store returns candidate IDs, and your application loads the full rows from the primary database.
