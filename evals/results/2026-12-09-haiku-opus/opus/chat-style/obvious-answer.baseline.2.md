```bash
python --version
```

On macOS and many Linux systems, `python` may not exist or may point to an old Python 2, so try this as well:

```bash
python3 --version
```

On Windows, you can also use the launcher:

```bash
py --version
```

To check from inside Python:

```python
import sys
print(sys.version)
```
