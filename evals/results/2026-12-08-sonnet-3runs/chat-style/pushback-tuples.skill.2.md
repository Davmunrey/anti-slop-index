No. Iterating over a list and over a tuple of the same length takes essentially the same time in CPython, so the difference is not worth choosing on.

Tuples do have small real advantages: they use a little less memory and are slightly faster to create. Those are different from iteration speed, and may be what you read about.

To check on your machine: `python3 -m timeit -s "a=list(range(1000)); b=tuple(a)" "for x in a: pass"` and the same with `b`.
