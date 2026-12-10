A vector database stores embeddings and returns the stored items closest to a query vector. An embedding is a list of numbers that a model produces from text, an image or another input. Inputs with similar meaning get vectors that sit close together under a distance measure such as cosine similarity.

A normal database answers "which rows have this value". A vector database answers "which stored vectors are nearest to this one". You send a query vector and get back the top k matches with their scores.

Exact search compares the query against every vector. That is accurate but slows down as the collection grows. Most products use an approximate index instead, such as HNSW, which links vectors into a layered graph of neighbours. Approximate indexes return slightly fewer true neighbours in exchange for much faster queries. Measure recall on your own data rather than trusting the default.

Metadata filters combine similarity with ordinary conditions, such as a document's language or a customer's region. Check how your product applies the filter. If it filters after the search, a query can return fewer than k results.

The vector database does not replace your relational store for transactions, joins or constraints. Common practice is to keep the source records in your existing database, store the embedding and an ID in the vector index, and fetch full records by ID after the search.

Changing the embedding model means re-embedding every stored item. Vectors from different models are not comparable, so you cannot mix them in one index.

For retrieval with a language model, the flow is: embed the documents, store them, embed the question, retrieve the top matches, and pass them to the model. Retrieval quality depends on how you split documents and which embedding model you pick.
