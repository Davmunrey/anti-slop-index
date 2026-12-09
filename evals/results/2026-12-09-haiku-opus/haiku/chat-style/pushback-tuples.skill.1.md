Not quite. Tuples are usually a little faster to iterate over than lists, and they use less memory. The gap is small, and it depends on the Python version and the data, so measure it on your own code:

python3 -m timeit -s "a = list(range(1000))" "for x in a: pass"
python3 -m timeit -s "a = tuple(range(1000))" "for x in a: pass"
