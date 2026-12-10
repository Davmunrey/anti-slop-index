A vector database stores embeddings, the lists of floating-point numbers that a model produces from text, images or other data. Given a query vector, it returns the stored vectors closest to it.

If you have used a relational database, the query model is different. A B-tree index answers "which rows have this exact value" or "which rows fall in this range." A vector index answers "which stored items are most similar to this one." Similarity is a distance, so you choose a metric when you create the index. Cosine similarity compares direction and ignores length, which suits most text embeddings. Dot product and Euclidean distance are the other common choices. The model's documentation says which one it was trained for. Using a different one usually gives worse results, and it does not raise an error.

Exact search compares the query with every stored vector. That is accurate, and it becomes slow once the table holds millions of rows. Approximate nearest-neighbour indexes such as HNSW and IVF trade some recall for much lower latency. Recall is the fraction of the true nearest neighbours that the index returns. A setting that speeds up queries can quietly lower recall, so measure it on a sample of real queries before you tune for speed.

Most real queries also filter on ordinary fields, such as tenant ID, date or category. Some systems apply the filter before the vector search and some apply it after. The choice changes both speed and result count. A post-filter can return fewer results than you asked for, so check how your database handles it.

Keep your relational database as the source of truth. Store the ID and the embedding alongside each row, and treat the vector index as a derived store that you can rebuild from the source.
