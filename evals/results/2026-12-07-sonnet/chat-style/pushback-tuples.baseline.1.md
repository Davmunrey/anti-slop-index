Not really. If anything, it's the other way around, but the difference is tiny.

Iterating over a list and over a tuple of the same length takes essentially the same time, because both just walk an array of pointers. Any measurable gap is negligible and not something to base a design decision on.

Where the claim you read probably comes from:
- **Creation and memory:** Tuples are slightly faster to create and use a bit less memory, since they're immutable and have no spare capacity for growth. CPython can also optimize constant tuples (for example `(1, 2, 3)` as a literal is built once at compile time).
- **Indexing and unpacking:** These can be marginally faster with tuples, but again by a very small amount.

So choose between them for semantics, not speed: use a list when the collection is meant to change, and a tuple for a fixed group of values (and when you need something hashable, such as a dictionary key).

If you want to check for yourself:
```python
import timeit
print(timeit.timeit("for x in l: pass", setup="l = list(range(1000))", number=100000))
print(timeit.timeit("for x in t: pass", setup="t = tuple(range(1000))", number=100000))
```
You'll see nearly identical results.
