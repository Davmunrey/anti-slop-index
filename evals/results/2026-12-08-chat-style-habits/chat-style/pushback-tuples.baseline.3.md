No, that's not right. Iterating over a list and over a tuple takes essentially the same time in CPython. Both are arrays of pointers, and the loop does the same work per element. Any difference you measure is tiny and not something to design around.

What you may have read is that tuples are a bit faster to create and use slightly less memory, because they're immutable and have no spare capacity for growth. Constant tuples can also be built once at compile time. Those effects are real but small.

Choose between them on meaning, not speed: a tuple for a fixed group of values (a coordinate, a record), a list for a collection that changes. If you want to check, `timeit` on a loop over each will show nearly identical numbers.
