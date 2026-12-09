A vector database stores data as numbers instead of rows and text. Those numbers are called embeddings. An embedding is a list of floating-point values, often a few hundred to a few thousand long, that represents the meaning of a piece of content. A model produces it. Sentences with similar meaning produce vectors that sit close together in that high-dimensional space.

If you have used a relational database, the main difference is the query. You do not ask for rows where a column equals a value. You give the database a query vector and ask for the stored vectors nearest to it. The usual distance measures are cosine similarity, dot product, and Euclidean distance. The result is a ranked list of the most similar items.

This is what makes semantic search work. A user can search for "how do I cancel my plan" and find a document titled "Ending your subscription," because the two phrases have similar embeddings even though they share no keywords.

Most vector databases store three things together: the vector, an ID, and metadata such as a document title, a date, or a tenant ID. Metadata filters matter in practice. You might want the nearest vectors among documents from one customer, or among documents published this year.

The hard part is speed at scale. Comparing a query against every stored vector is exact but slow once you have millions of items. Vector databases therefore use approximate nearest neighbor indexes, such as HNSW or IVF. These trade a small amount of recall for large gains in latency. You can tune that trade-off.

For a backend developer, the practical questions are these. Which embedding model will you use, and will you need to re-embed everything if you change it? Do you need hybrid search that combines vectors with keyword matching? How will you handle updates and deletes, since some indexes are slow to modify? And do you want a dedicated service, or a vector extension in the database you already run?

In short, a vector database is a store and index for embeddings, optimized for finding the items whose meaning is closest to a query. It is a useful tool, but it does not replace your existing database. It usually sits beside it and holds the data that needs similarity search.
