Not really. For iteration, lists and tuples are essentially the same speed in CPython. Any difference is tiny, and it can go either way depending on the Python version and the machine.

**Why they're about equal**

Both store their elements as a contiguous array of pointers, and both have specialized iterators that walk that array. A `for` loop over either does the same work per item.

You can check this yourself:

```python
import timeit

lst = list(range(1_000_000))
tup = tuple(lst)

print(timeit.timeit(lambda: [x for x in lst], number=50))
print(timeit.timeit(lambda: [x for x in tup], number=50))
```

You'll typically see the two numbers within a few percent of each other, with the winner changing between runs.

**Where tuples do have an edge**

You may be remembering a related claim that's true in the other direction:

- **Creation:** a tuple of constants such as `(1, 2, 3)` can be built once at compile time and reused. A list literal is built fresh every time the line runs.
- **Memory:** a tuple is slightly smaller, since it has no spare capacity for growth.
- **Hashability:** tuples (of hashable items) can be dictionary keys and set members.

**Where lists win**

Lists are mutable, so if you need to append, remove or change items, use a list. Converting back and forth costs more than any difference in iteration speed.

**The practical rule:** choose by meaning, not speed. Use a tuple for a fixed record ("this point is `(x, y)`") and a list for a variable collection of similar items. If performance really matters, measure your own code, because the container type is very unlikely to be the bottleneck.
