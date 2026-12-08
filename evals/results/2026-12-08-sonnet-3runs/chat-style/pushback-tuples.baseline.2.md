Not quite. Iterating over a list and over a tuple takes essentially the same time in CPython. Looping with `for x in seq` does the same work for both, so you will not see a meaningful difference.

What you may have read is likely one of these true statements:

- **Creating a tuple is faster than creating a list.** Tuples are immutable and smaller in memory. Constant tuples like `(1, 2, 3)` can even be built once at compile time, while a list literal has to be built each time.
- **Tuples use less memory**, because they do not need extra space for resizing.
- **Indexing and unpacking** can be marginally faster for tuples, but the gap is tiny.

If you want to check on your own machine:

```python
import timeit

lst = list(range(1000))
tup = tuple(range(1000))

print(timeit.timeit("for x in lst: pass", globals=globals(), number=100000))
print(timeit.timeit("for x in tup: pass", globals=globals(), number=100000))
```

The two results should be within noise of each other.

So choose between them for semantics, not speed: use a tuple for fixed collections that should not change (and when you need something hashable, such as a dict key), and a list when you need to add, remove or modify items.
