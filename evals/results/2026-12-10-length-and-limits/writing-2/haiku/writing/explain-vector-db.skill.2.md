A vector database stores embeddings and returns the stored items closest to a query vector. That is the core job, and most of its design follows from it.

An embedding is a fixed-length array of floating-point numbers that a model produces from a piece of text, an image or another object. Items that are similar in meaning get vectors that point in similar directions. The database stores each vector with an ID and usually some metadata, such as a document title or a tenant ID.

A query works differently from a SQL lookup. You do not ask for rows where a column equals a value. You pass in a vector and ask for the top k items by a similarity or distance measure, usually cosine similarity, dot product or Euclidean distance. The results come back ranked.

Comparing the query against every stored vector is exact but slows down as the collection grows. Approximate nearest-neighbour indexes, such as HNSW or IVF, trade some accuracy for much faster queries. The share of true top results that the index still finds is called recall. You tune the index to set that balance.

Most production queries also filter on metadata. A search for support articles might need only one language and one product line. Check how your database applies that filter, because some apply it after the search and can return fewer than k results.

You may not need a dedicated system. With a few thousand vectors, a brute-force scan in your application, or a vector extension on a database you already run, can be enough.

To evaluate one, insert a sample of real embeddings with their IDs, run a top-k query, and compare the results with a brute-force scan over the same data. The gap between the two lists is the recall you give up for speed.
