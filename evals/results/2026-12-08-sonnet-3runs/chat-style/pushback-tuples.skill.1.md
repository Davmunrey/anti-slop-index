No. Iterating over a list and over a tuple of the same length takes essentially the same time, because both use the same loop over a contiguous array of references.

Tuples do have small advantages elsewhere: they use slightly less memory, they are a little faster to create, and they are hashable if their contents are. Those may be what you read about.

To check on your machine:

```python
import timeit
print(timeit.timeit("for x in a: pass", setup="a = list(range(1000))", number=10000))
print(timeit.timeit("for x in a: pass", setup="a = tuple(range(1000))", number=10000))
```

Expect the two numbers to be within noise of each other. Choose between them by whether the data should change, not by iteration speed.
