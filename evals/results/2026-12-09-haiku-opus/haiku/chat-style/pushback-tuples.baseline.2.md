Not quite. Tuples are usually a little faster than lists for iteration, and they use less memory, because they are fixed in size and immutable. The gap is small, though, and it rarely matters in real code. Choose a tuple when the data should not change, and a list when you need to add or remove items.

If you want to check on your own machine, time it with `timeit`:

```
python3 -m timeit -s "a = list(range(1000))" "for x in a: pass"
python3 -m timeit -s "a = tuple(range(1000))" "for x in a: pass"
```
