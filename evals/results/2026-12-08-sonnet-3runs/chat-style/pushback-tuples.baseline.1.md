Not really. Iterating over a list and iterating over a tuple run at essentially the same speed in CPython. Both are contiguous arrays of pointers, and the loop does the same work for each element. Any difference you measure is within noise.

You may have read something that mixed up other differences:

- **Creation is faster for tuples.** A tuple of constants can be built once at compile time, and tuples are cheaper to allocate. For example, `(1, 2, 3)` is faster to create than `[1, 2, 3]`.
- **Tuples use less memory.** They don't carry the extra space lists keep for growing.
- **Lists are mutable, tuples aren't.** That is the real reason to choose one over the other, not iteration speed.

You can check it yourself:

```python
import timeit

lst = list(range(1_000_000))
tup = tuple(lst)

print(timeit.timeit(lambda: [x for x in lst], number=50))
print(timeit.timeit(lambda: [x for x in tup], number=50))
```

The two timings will be very close.

So pick based on meaning: a tuple for a fixed collection of items, a list for a collection that changes.
