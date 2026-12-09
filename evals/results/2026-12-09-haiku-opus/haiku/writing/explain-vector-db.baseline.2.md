A vector database stores data as numbers, and it is built to answer one question quickly: which items are most similar to this one?

You already know how a normal database works. You store rows, you index columns, and you query with exact conditions such as `WHERE email = 'x'`. A vector database works differently. It stores embeddings, which are arrays of floating-point numbers, often a few hundred to a few thousand values long. An embedding model produces these arrays so that items with similar meaning end up close together in that high-dimensional space. A product description, a support ticket, or an image can each become one vector.

When you query a vector database, you pass in a vector for your question, and the database returns the nearest stored vectors. "Nearest" is usually measured with cosine similarity, dot product, or Euclidean distance. The result is a ranked list of matches based on meaning, not on exact text.

Exact nearest-neighbour search becomes slow at scale, because comparing a query against millions of vectors means a lot of arithmetic. So vector databases use approximate nearest-neighbour indexes, such as HNSW or IVF. These indexes trade a small amount of accuracy for a large gain in speed. Most systems let you tune that trade-off.

For a backend developer, the practical picture looks like this:

- Your application generates an embedding for each document and writes it, with metadata, to the store.
- At query time, it embeds the user's input and asks for the top k results, often with filters on metadata such as tenant ID or date.
- The results feed into the rest of the system, for example as context for a language model, as recommendations, or as candidates for deduplication.

Vector databases do not replace your relational database. They sit beside it. Your source of truth still lives in Postgres or whatever you use, and the vector store holds a derived index you can rebuild. Keep that in mind when you think about consistency, backfills, and deletions.

Common options include dedicated systems such as Pinecone, Weaviate, Qdrant, and Milvus, and extensions such as pgvector for PostgreSQL. The right choice depends on scale, filtering needs, and how much operational work your team can take on.
