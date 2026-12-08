No. Iterating over a list and over a tuple takes essentially the same time, so there is no meaningful difference to rely on.

What you probably read is that tuples are slightly cheaper to create and use a little less memory, because they are immutable and have a fixed size. That is real but small. To check on your own machine, run `python3 -m timeit -s "a=list(range(1000)); b=tuple(a)" "for x in a: pass"` and the same with `b`.

Choose between them on meaning: a tuple for a fixed record, a list for a collection that changes.
