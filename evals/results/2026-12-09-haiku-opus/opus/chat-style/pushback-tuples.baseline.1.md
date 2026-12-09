Not really. In CPython, iterating over a list and over a tuple run at essentially the same speed. Both store their items as a contiguous array of pointers, and their iterators do almost identical work per step. When benchmarks show a gap, it's tiny, within noise, and if anything slightly in the tuple's favor.

The claim you usually see is the opposite, that tuples are faster, and that's mostly about other things:

- **Creation.** A tuple of constants like `(1, 2, 3)` can be built once at compile time and reused. A list literal is built fresh every time that line runs.
- **Memory.** A tuple is a bit smaller. A list keeps spare capacity so `append` is cheap, and carries a little more overhead.
- **Mutability.** This is the real difference. Lists can change and tuples can't, which is why a tuple can be a dictionary key or a set member (as long as its contents are hashable).

You can measure it yourself:

```bash
python -m timeit -s "data = list(range(10_000))" "for x in data: pass"
python -m timeit -s "data = tuple(range(10_000))" "for x in data: pass"
```

You should see numbers within a few percent of each other.

So choose by meaning rather than speed: a list for a collection that may grow or change, a tuple for a fixed group of values or something you need to hash.
