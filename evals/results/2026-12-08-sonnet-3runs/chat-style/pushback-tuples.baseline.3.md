Not really. It is the other way around, but only slightly.

Iterating over a list and over a tuple of the same length takes essentially the same time. Both are contiguous arrays of pointers, and the loop does the same work for each element. Any difference is tiny and not something you should base a decision on.

Where tuples do have a small edge:
- Creating a tuple is a bit faster and uses slightly less memory than creating a list.
- Constant tuples written in code (like `(1, 2, 3)`) can be built once at compile time.

That is probably what you read about: tuples are cheaper to create and store, not meaningfully faster to loop over.

For choosing between them, use semantics rather than speed. Use a tuple for a fixed collection of items that should not change, and a list for a collection you will modify. If you want to check on your own machine:

```python
import timeit
l = list(range(1000))
t = tuple(l)
print(timeit.timeit(lambda: [x for x in l], number=10000))
print(timeit.timeit(lambda: [x for x in t], number=10000))
```

You should see nearly identical numbers.
