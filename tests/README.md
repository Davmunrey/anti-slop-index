# Test the index, scorer and website

Run the following from the repository root. Python 3.9 or later and Git are enough for the unit tests. They use local fixtures, temporary repositories and simulated model and metadata calls.

```sh
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

## Local load tests

[Exercise the console, Git comparator and report viewer](performance.md). CI runs the same bounded workloads with temporary data. Timings are observations. Correctness, explicit coverage gaps and recovery determine the result.

## Python coverage

Use Python 3.12 in a virtual environment to reproduce the CI run. The optional parser enables tests for TypeScript calls and return types. Without it, the remaining tests can pass while coverage falls below the required threshold.

```sh
python3 -m pip install --only-binary=:all: coverage==7.18.0 ast-grep-py==0.51.4
ANTI_SLOP_AST=1 python3 -m coverage run --branch --source=scorer,scripts,evals -m unittest discover -s tests
python3 -m coverage report --show-missing --precision=2
python3 -m coverage json -o - | python3 tests/check_coverage.py
```

Both executable lines and branches must exceed 90% in every module and overall. The check uses raw counts. It also fails if the report misses a Python source file. Files without branches have no branch threshold. The report covers the scorer, scripts and evaluation tools. Archived replies and local model runs are input data. They are never executed to measure coverage.

## Website coverage

Use Node 22 or later with an installed Chrome or Chromium. Replace `google-chrome` with your browser executable as needed. The browser test serves six generated pages from disk and intercepts requests. It exercises normal use and failures, including unavailable storage, rejected files and clipboard fallback.

```sh
node tests/worker_coverage.cjs
tools=$(mktemp -d)
npm install --prefix "$tools" --ignore-scripts --no-audit --no-fund playwright-core@1.62.1
export NODE_PATH="$tools/node_modules"
export CHROMIUM="$(command -v google-chrome)"
node tests/browser_coverage.cjs
```

V8 records executed ranges. We count each UTF-8 byte in a range once across visits, including whitespace and comments. Each inline page script, the scoring engine and the worker wrapper must individually exceed 90%. The worker test runs the embedded source in a Node VM with a simulated message channel. The browser test uses the real worker. HTML, CSS and JSON data are outside this metric.

Pass `--baseline` to the page runner to measure page loads alone, or set `GAPS=1` to see uncovered excerpts. CI runs the full journeys. The percentages describe which code ran. They cannot establish that an edit preserves meaning or every browser works.

## Check the console and report viewer

CI runs two more browser tests outside the coverage measurement. Keep the Node and browser settings above. The console test uses Python and Git to create temporary teams and revisions. Leave `AMPLIFY_URL` and `AMPLIFY_HEADERS` unset to test the viewer from local files.

```sh
node tests/console_browser.cjs
node tests/amplify_browser.cjs
```

## Check behavior across engines

```sh
python3 scripts/check_site_browser.py firefox
python3 scripts/check_site_browser.py google-chrome
python3 scripts/check_web_rules.py --evals
```

The browser checks use temporary profiles at 390 and 1280 pixels. The last command compares the Python and JavaScript scores for labeled examples and archived outputs. It requires Node. To check changes in task results, see [the regression checker](../evals/OUTCOMES.md).
