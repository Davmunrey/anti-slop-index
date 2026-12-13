# Update CI tools

Dependabot reads the exact versions in `requirements.txt` and `package.json`.
These manifests list CI tools and add no dependencies to either published package.
Review jobs install fixed versions from the workflow and never read manifests
from a pull request.

After reviewing a Dependabot change to either file, run these commands from
the repository root on the update branch.

```sh
python3 .github/tools/sync.py --write
git diff
python3 -m unittest discover -s tests -p test_advisories.py
```

Check each changed version and commit the workflow and advisory edits on the
same branch. CI runs the check offline and reports drift until the pins match.
Omit `--write` to check locally without editing files. The optional Trazum CLI
follows its [example guide](../../examples/console/trazum.md).
