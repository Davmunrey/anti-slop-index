No. In CPython, iterating over a list and over a tuple runs at essentially the same speed. Both store an array of pointers, and their iterators do the same work.

Where they do differ:

- Tuples are slightly faster to create and use a little less memory.
- A tuple of constants written in your source code can be built once when the code is compiled, while a list literal is built again each time the line runs.

To measure it on your own Python version:

```
python3 -m timeit -s "x = list(range(1000))" "for i in x: pass"
python3 -m timeit -s "x = tuple(range(1000))" "for i in x: pass"
```

Choose between them by meaning rather than speed: a list for a collection you change, a tuple for a fixed group of values.
