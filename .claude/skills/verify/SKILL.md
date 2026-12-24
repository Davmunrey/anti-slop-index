---
name: verify
description: Verify a change to this repository by running it. Use before reporting that work here is done, before opening a pull request and after fixing a review finding. Covers the reviewer CLI, the team console, the site and the scorer.
metadata:
  internal: true
---

# Verify a change

Run the surface you changed and read its output. Passing unit tests alone do not show that a command or page works. Use the invented examples below. Never use a real console database, a provider key, a repository secret or a frozen case under `evals/results`.

## 1. Set up once per shell

Run everything from the repository root, in one shell.

```sh
root=$PWD; work=$(mktemp -d); unset GIT_CONFIG_COUNT
python3 -m venv "$work/venv"
"$work/venv/bin/pip" install -q --only-binary=:all: ruff==0.17.8 ast-grep-py==0.51.4
npm install --prefix "$work/ui" --ignore-scripts --no-audit --no-fund oxlint@1.97.0 playwright-core@1.62.1
export PATH="$work/venv/bin:$work/ui/node_modules/.bin:$PATH" NODE_PATH="$work/ui/node_modules" ANTI_SLOP_AST=1
export CHROMIUM="$(command -v google-chrome || command -v chromium)"
git --no-lazy-fetch --version && test -n "$CHROMIUM" && echo ready
```

The versions match [CI](../../../.github/workflows/ci.yml). If they differ, use the ones in CI and fix this file.

Two traps make about 20 tests fail in a cloud container on code that is fine:

- `GIT_CONFIG_COUNT` in the environment makes `slop-code graph` refuse to run, by design. The setup unsets it.
- An old Git rejects `--no-lazy-fetch`: 2.43 does, 2.56 does not. If the setup does not print `ready`, install a newer one for this shell only. On Linux x64:

```sh
curl -fsSL https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.10.0-1.tar.bz2 -o "$work/mamba.tar.bz2"
echo "ac4e93e4e20c41525042e7c789efc6a3a615a954dfed52afebe83ddafe4199ad  $work/mamba.tar.bz2" | sha256sum -c
tar xjf "$work/mamba.tar.bz2" -C "$work" bin/micromamba
"$work/bin/micromamba" create -y -q -r "$work/mamba" -p "$work/git" --override-channels -c conda-forge git
ln -s "$work/git/bin/git" "$work/venv/bin/git"; hash -r; git --no-lazy-fetch --version
```

If you cannot get a newer Git, say so. Flow A and the Git tests are then untested, and CI has to cover them.

## 2. Checks for every change

```sh
python3 scripts/validate.py
python3 -m unittest discover -s tests
```

Expect `ok:` from the first and `OK` from the second, with no failures. Do not write off a failure as known before you have read it. `python3 scripts/contribute.py --base origin/main` lists further checks for your paths.

## 3. Drive the surface you changed

### A. The reviewer: catch a broken rule in a pull request

Changes to `scorer/`, `bin/` or the review workflows.

```sh
node bin/anti-slop.cjs code cases --replay examples/booking/pair.json
demo="$work/demo"; mkdir -p "$demo/examples/pr-review"
cp -R examples/pr-review/checkout "$demo/examples/pr-review/"; cp anti-slop.contracts.json "$demo/"
cd "$demo"; git init -q -b main; git config user.name t; git config user.email t@example.invalid; git config commit.gpgsign false
git add .; git commit -qm original
sed -i.bak 's/>=/>/' examples/pr-review/checkout/shipping.ts; git commit -qm broken examples/pr-review/checkout/shipping.ts
node "$root/bin/anti-slop.cjs" code compare --base HEAD~1 --head HEAD --impact; echo "exit $?"
sed -i.bak 's/totalCents > /totalCents >= /' examples/pr-review/checkout/shipping.ts
echo '// Customers qualify at the threshold.' >> examples/pr-review/checkout/shipping.ts; git commit -qm fixed examples/pr-review/checkout/shipping.ts
node "$root/bin/anti-slop.cjs" code compare --base HEAD~2 --head HEAD; echo "exit $?"; cd "$root"
```

- The replay prints `matched`, `LOGIC001 on line 4` and `Correction no findings`.
- The broken commit exits 1 with `LOGIC001` at `shipping.ts` 5:3 and names `cart.ts` line 3 as a dependent.
- The fixed commit exits 0 with 0 findings. A finding here is a false alarm, as serious as a miss.

A change to what the model review detects also needs the measurement in [HANDOFF.md](../../../HANDOFF.md). Do not start a benchmark workflow without the owner's yes.

### B. The team console: import a review and record a decision

Changes to `scorer/console*` or `scorer/console/`.

```sh
export ANTI_SLOP_DB="$work/db/console.sqlite3"
python3 -m scorer.console start --port 8799 > "$work/key" 2> "$work/log" & console=$!; sleep 1
for i in $(seq 20); do
  kill -0 "$console" 2>/dev/null || { cat "$work/log"; break; }
  curl -fsS --noproxy '*' http://127.0.0.1:8799/health 2>/dev/null && break; sleep 0.5
done
ANTI_SLOP_CONSOLE_KEY="$(cat "$work/key")" ANTI_SLOP_URL=http://127.0.0.1:8799 \
  python3 -m scorer.console push --repo example/checkout --label Shipping examples/console/shipping.json
curl -s --noproxy '*' -o /dev/null -w '%{http_code}\n' -H 'Content-Type: application/json' -d '{}' http://127.0.0.1:8799/api/state
kill "$console"
node tests/console_browser.cjs
```

If it stops with `Check the database path, permissions and listen address`, the port is probably taken: pick another one. Expect `{"ok":true}`, `Imported review 1.`, then `401` for the request without a key. The browser test starts its own server and signs in, imports, decides, changes roles and checks a phone width. It ends with `Console browser checks passed.` To see the screens, create a folder, set `CONSOLE_SCREENSHOTS` to it and open the images.

### C. The site and the scorer

Changes to `scripts/`, `scorer/rules/`, `index/` or `skills/`.

```sh
python3 scripts/build_index.py; python3 scripts/build_site.py; git status --short
python3 scripts/check_site_browser.py "$CHROMIUM"
node tests/browser_coverage.cjs
printf '%s\n' 'It’s worth noting that search now takes 80 ms.' | python3 scorer/slop_score.py - --domain writing
```

Expect `All six pages passed`, every page above 90%, and `W006` with score 10.0. `git status` must list only files you meant to change. For a visual change, serve the root with `python3 -m http.server 4173 --bind 127.0.0.1`, open `/docs/` at 390 and 1280 pixels in light and dark, and compare it with [BRAND.md](../../../BRAND.md).

## 4. Edge cases to try

Pick those near your change.

- Reviewer: one below, at and one above a limit; a renamed, deleted, binary or empty file; a syntax error, which must read as a finding or as incomplete, never as passed.
- Console: a wrong key, a malformed body, the same report twice (it returns the existing review), a `viewer` trying to decide, two teams that must not see each other.
- Scorer: an empty file, another language, a human-written near miss.
- Untrusted text: a file name or comment with Markdown, HTML or an instruction in it. It must stay data.

## 5. Stop and report

```sh
git status --short
kill "$console" 2>/dev/null; rm -rf "${work:?}"; unset ANTI_SLOP_DB
```

Report each command, its result and the commit you ran it on. List what you did not run and why. These always stay untested here: the published site, comments on a real pull request, the free model on a runner, macOS and Windows, and the Docker console when there is no Docker.
