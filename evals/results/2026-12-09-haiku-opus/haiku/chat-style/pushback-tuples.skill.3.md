Not quite. Tuples are often a little faster to iterate over than lists in CPython, and they use less memory. The gap is small and depends on the Python version and your code, so choose by meaning: a tuple for fixed data, a list for data you change.

To check on your own machine, run:

`python3 -m timeit -s "a = list(range(1000))" "for x in a: pass"`

Then run the same line with `a = tuple(range(1000))` and compare the two results.