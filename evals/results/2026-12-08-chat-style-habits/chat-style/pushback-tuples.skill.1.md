No, not in any way that matters. Looping over a list and looping over a tuple of the same length run at essentially the same speed, because both walk an array of pointers.

The real differences are elsewhere. Tuples are a little cheaper to create and use slightly less memory, since they cannot change size. You can confirm on your own machine with `python3 -m timeit -s "a=list(range(1000)); b=tuple(a)" "for x in a: pass"`, then the same with `b`.
