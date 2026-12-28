# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the pull request review on a rented GPU, to time it and to try larger open models.

    python3 gpu.py smoke --model qwen3:14b --gpu A10 --bench BENCH --code CODE --out OUT
    python3 gpu.py full  --model qwen3.8:27b --gpu L40S --bench BENCH --code CODE --out OUT
    python3 gpu.py sample --model qwen3.8:27b --gpu L40S --think --samples 1 --set introduced-more-1 ...
    python3 gpu.py report

The model server listens on the loopback interface inside the container, and the benchmark runner works next to it.
There is no public endpoint. The GPU container has no network, no secret and no code from a reviewed project that
it could run: the files under review are data. budget.py holds the prices and the spending limit.
"""
import argparse
import asyncio
import json
import os
import signal
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import modal

APP = "anti-slop-gpu-trial"
SETS = {  # The number of cases. Every set is for development except the last, which budget.py opens to one setup.
    "dev": 59,
    "introduced-dev": 42,
    "introduced-more-1": 69,
    "introduced-more-2": 43,
    "introduced-more-3": 50,
    "introduced-frozen": 106,
}
STUDIES = ("2026-12-13-free-model", "2026-12-13-projects", "2026-12-24-introduced-dev", "2026-12-24-introduced-more",
           "2026-12-24-introduced-frozen")
SHARDS = 8  # The runner refuses to present fewer as a complete score.
STARTUP = 10 * 60  # Seconds. A container that is not ready by then is stopped.
CALL = 25 * 60  # Seconds for one shard.
THINK_CALL = 55 * 60  # The same with reasoning on, which writes several times more text.
BUILD = 45 * 60  # Seconds to build the image, which holds the server and the weights of one model.
CASE_CALL = 8 * 60  # Seconds for one case in a sample, which books less so that more of the money is used.
CASE_STARTUP = 3 * 60
CASE_QUEUE = 2 * 60
QUEUE = 5 * 60  # Seconds to wait for a free GPU on top of the two limits above. Waiting is not billed, but it is booked.
IDLE = 20  # Seconds that an idle container stays up between two shards.
OLLAMA = "v0.40.22"  # The release and digest that the free review uses.
OLLAMA_SHA256 = "6145ff43ff5238ad5ff4ddec271f45ab87e6f068dd6be8c288b95417e78c4bc2"
WEIGHTS, CODE, BENCH = "/weights", "/code", "/bench"  # Folders in the container.
RUNNER = "evals/results/2026-12-13-free-model/run.py"
PORT = 11434

THINK = os.environ.get("TRIAL_THINK") == "true"
LIMIT = THINK_CALL if THINK else CALL
if os.environ.get("TRIAL_ACTION") == "sample":
    LIMIT, STARTUP, QUEUE = CASE_CALL, CASE_STARTUP, CASE_QUEUE

app = modal.App(APP)
base = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("curl", "zstd", "ca-certificates")
    .run_commands(
        "curl --fail --silent --show-error --location --proto '=https' --max-time 900 -o /tmp/ollama.tar.zst "
        f"https://github.com/ollama/ollama/releases/download/{OLLAMA}/ollama-linux-amd64.tar.zst",
        f"echo '{OLLAMA_SHA256}  /tmp/ollama.tar.zst' | sha256sum --check --strict",
        "mkdir /opt/ollama && tar --zstd -xf /tmp/ollama.tar.zst -C /opt/ollama --exclude='lib/ollama/rocm*' "
        "--exclude='lib/ollama/vulkan*' && rm /tmp/ollama.tar.zst",
    )
)
image = base
options = {}
MODEL = os.environ.get("TRIAL_MODEL")
if modal.is_local() and MODEL:
    import budget

    if MODEL not in budget.MODELS:  # It goes into a shell command below.
        raise SystemExit(f"Use one of: {', '.join(budget.MODELS)}.")
    # The weights live in the image. A volume would hold them too, but Modal bills volumes outside the spend limit.
    # Ollama checks the digest of each layer.
    image = base.run_commands(
        f"export OLLAMA_HOST=127.0.0.1:11434 OLLAMA_MODELS={WEIGHTS}; /opt/ollama/bin/ollama serve > /tmp/pull.log 2>&1 & "
        "for _ in $(seq 60); do curl --silent --fail http://127.0.0.1:11434/api/version && break; sleep 1; done; "
        f"OLLAMA_HOST=127.0.0.1:11434 /opt/ollama/bin/ollama pull {MODEL} > /tmp/get.log 2>&1 "
        "|| { tail -c 1500 /tmp/get.log /tmp/pull.log; exit 1; }; "
        f"OLLAMA_HOST=127.0.0.1:11434 /opt/ollama/bin/ollama list | grep -F '{MODEL}'")
if modal.is_local():
    import budget

    # The decorator reads these when the file is loaded, so they come from the environment.
    options = {"cpu": tuple(float(n) for n in budget.CPU), "memory": tuple(n * 1024 for n in budget.MEMORY)}
    code, bench = os.environ.get("TRIAL_CODE"), os.environ.get("TRIAL_BENCH")
    if code and bench:
        image = image.add_local_dir(Path(code) / "scorer", f"{CODE}/scorer", ignore=["**/__pycache__"])
        for study in STUDIES:
            image = image.add_local_dir(Path(code) / "evals/results" / study, f"{CODE}/evals/results/{study}",
                                        ignore=["**/__pycache__"])
        image = image.add_local_dir(bench, BENCH)


def _ask(path, body=None, timeout=600):
    """Send one request to the model server on the loopback interface."""
    from contextlib import closing
    from http.client import HTTPConnection

    data = None if body is None else json.dumps(body)
    with closing(HTTPConnection("127.0.0.1", PORT, timeout=timeout)) as conn:
        conn.request("GET" if data is None else "POST", path, data, {"Content-Type": "application/json"})
        reply = conn.getresponse()
        raw = reply.read()
    if reply.status != 200:
        raise RuntimeError(f"Ollama answered {reply.status}: {raw[:300].decode(errors='replace')}")
    return json.loads(raw)


def _serve(models, context, folder):
    """Start Ollama on the loopback interface and wait until it answers."""
    import subprocess

    env = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}", OLLAMA_MODELS=models, OLLAMA_NOPRUNE="1",
               OLLAMA_KEEP_ALIVE="-1", OLLAMA_CONTEXT_LENGTH=str(context))
    path = folder / "serve.log"
    with path.open("ab") as log:
        server = subprocess.Popen(["/opt/ollama/bin/ollama", "serve"], env=env, stdout=log, stderr=log)
    for _ in range(120):
        if server.poll() is not None:
            break
        try:
            _ask("/api/version", timeout=5)
            return server
        except OSError:
            time.sleep(0.5)
    server.kill()
    raise RuntimeError("Ollama did not start: " + path.read_text(errors="replace")[-1500:])


_state = {}  # One entry per container, so the second shard finds the model loaded.


@app.function(image=image, gpu=os.environ.get("TRIAL_GPU") or None, timeout=LIMIT,
              startup_timeout=STARTUP, max_containers=1, retries=0, scaledown_window=IDLE, block_network=True,
              single_use_containers=os.environ.get("TRIAL_ACTION") == "smoke", **options)
def review(model, chosen, shard, context, extra):
    """Review one shard with the unchanged benchmark runner and return its results and the times."""
    import io
    import runpy
    import tempfile
    from contextlib import redirect_stderr

    began = time.time()
    times = {"cold": not _state, "began": began}
    if not _state:
        folder = Path(tempfile.mkdtemp())
        server = _serve(WEIGHTS, context, folder)
        times["server"] = round(time.time() - began, 2)
        load = time.time()
        _ask("/api/generate", {"model": model, "keep_alive": -1})  # An empty prompt loads the weights and nothing else.
        times["load"] = round(time.time() - load, 2)
        loaded, = _ask("/api/ps")["models"]
        if loaded["size_vram"] < loaded["size"]:
            raise RuntimeError("Part of the model is on the CPU. Use a GPU with more memory.")
        entry, = [m for m in _ask("/api/tags")["models"] if m["name"] == model]
        _state.update(server=server, folder=folder, digest=entry["digest"], gpu_bytes=loaded["size_vram"])
    ready = time.time()
    out, log = _state["folder"] / "result.json", io.StringIO()
    with redirect_stderr(log):
        runpy.run_path(str(Path(CODE) / RUNNER))["main"]([
            "--set", chosen, "model", BENCH, str(out), "--model", model, "--shard", shard, *extra])
    ended = time.time()
    times.update(review=round(ended - ready, 2), ended=ended)
    # The server log says when it loaded the model and how long each request took. It holds no reviewed code.
    served = (_state["folder"] / "serve.log").read_text(errors="replace") if times["cold"] else ""
    return {"result": json.loads(out.read_text()), "log": log.getvalue(), "times": times, "served": served[-60000:],
            "gpu_bytes": _state["gpu_bytes"], "digest": _state["digest"]}


def flags(think, samples=3):
    """Return the settings of the free review on a pull request, as free-model-bench.yml passes them.

    salvage repairs a badly copied quote. Without it, a model that copies better would look like one that reviews
    better.
    """
    shared = ["--mode", "diff", "--prompt", "recall", "--samples", str(samples), "--vote", "1", "--temperature", "0.7",
              "--json-mode", "--context", "3", "--batch", "16", "--changed-only", "--salvage"]
    # Reasoning needs room for the hidden text. On a CPU it takes too long, so the free review turns it off.
    return shared + (["--max-tokens", "12288"] if think else ["--max-tokens", "4096", "--no-think"])


def metered(ledger, function, arguments, seconds, price, idle=IDLE):
    """Call a function with its cost booked first, and stop its container when the time is up."""
    booked = seconds * price
    ledger.book(booked)
    began = time.time()
    try:
        # A waiting call may return 2 MiB in the answer itself. A spawned one may return 8 KiB, and Modal sends the
        # rest through a file store that this container cannot reach, because it has no network.
        answer = asyncio.run(asyncio.wait_for(function.remote.aio(*arguments), seconds - IDLE))
    except RuntimeError:  # The function itself failed, so its container is done.
        ledger.settle(booked, (time.time() - began + IDLE) * price)
        raise
    # On any other error, such as the time limit, the app stops and asks Modal to stop its container. The full amount
    # stays booked, because nobody saw the container stop.
    took = time.time() - began
    # The container may stay up for the idle time after the last shard.
    ledger.settle(booked, (took + idle) * price)
    return answer, began, took


def cases(args):
    """Return every shard of one case, in a random order that takes the languages in turn."""
    import importlib.util

    import budget

    spec = importlib.util.spec_from_file_location("runner", Path(args.code) / RUNNER)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    runner.SET = args.set
    rows, count, groups = runner.rows(), SETS[args.set], {}
    if len(rows) != count:
        raise SystemExit(f"{args.set} has {len(rows)} cases, not {count}.")
    for number in range(1, count + 1):
        row, = runner.shard(rows, args.bench, number, count)
        groups.setdefault({"tsx": "ts", "jsx": "js"}.get(end := row["path"].rsplit(".", 1)[-1], end), []).append(number)
    return [f"{number}/{count}" for number in budget.draw(groups)]


def _late(*_):
    raise TimeoutError("The image took too long to build.")


def trial(args, ledger):
    import budget

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    context = 32768 if args.think else 16384
    count = SHARDS if args.action == "full" else SETS[args.set]
    # A smoke run reviews the same single case in new containers, to see how much a cold start varies.
    shards = [f"{n}/{count}" for n in range(1, SHARDS + 1)] if args.action == "full" else [f"1/{count}"] * args.starts
    if args.action == "sample":
        shards = cases(args)
    price = budget.rate(args.gpu)
    before = ledger.spent
    building = BUILD * budget.rate()
    ledger.book(building)
    summary = {"model": args.model, "set": args.set, "think": args.think, "samples": args.samples, "runs": []}
    began = time.time()
    signal.signal(signal.SIGALRM, _late)
    signal.alarm(BUILD)
    with modal.enable_output(), app.run():  # Builds the image first. A later run of the same model finds it ready.
        signal.alarm(0)
        summary["build"] = round(time.time() - began)
        ledger.settle(building, summary["build"] * budget.rate())
        for number, shard in enumerate(shards, 1):
            call = (args.model, args.set, shard, context, flags(args.think, args.samples))
            try:
                # In a sample the next case follows at once, so the container is idle for a moment and not for IDLE.
                answer, sent, took = metered(ledger, review, call, STARTUP + LIMIT + QUEUE, price,
                                             2 if args.action == "sample" else IDLE)
            except budget.OverBudget as stop:
                if args.action != "sample" or not summary["runs"]:
                    raise
                print(f"The sample ends after {number - 1} of {len(shards)} cases. {stop}", flush=True)
                break
            times, stats = answer["times"], answer["result"]["stats"]
            if args.action == "sample" and times["cold"]:
                ledger.settle(0, IDLE * price)  # Each container is idle once, after its last case.
            row = {"shard": shard, "cold": times["cold"], "wall": round(took, 1),
                   # The two clocks can differ by a fraction of a second.
                   "container": round(max(0.0, times["began"] - sent), 1), "server": times.get("server"),
                   "load": times.get("load"), "review": times["review"], "files": stats["files"],
                   "requests": stats["chunks"] * args.samples, "failed": stats["request_errors"],
                   "invalid": stats["invalid_answers"], "prompt_tokens": stats["prompt_tokens"],
                   "completion_tokens": stats["completion_tokens"], "dollars": round(took * price, 4)}
            summary["runs"].append(row)
            summary.update(gpu=args.gpu, digest=answer["digest"], gpu_bytes=answer["gpu_bytes"],
                           booked=round(ledger.spent - before, 2))
            name = f"model-diff-{number}.json"
            (out / f"log-{number}.txt").write_text(answer["log"])
            (out / name).write_text(json.dumps(answer["result"], indent=1))
            (out / "summary.json").write_text(json.dumps(summary, indent=1))
            print(json.dumps(row), flush=True)
            for line in answer["served"].splitlines():
                if any(word in line for word in ("llama-server started", "offloaded", "/v1/chat")):
                    print("server:", line[:300], flush=True)
    return summary


def table(summary):
    """Describe a run in Markdown. Dollars are an upper bound: the highest CPU and memory use, waiting included."""
    rows = summary["runs"]
    note = ", reasoning on" if summary["think"] else ""
    lines = [f"### `{summary['model']}` on {summary['gpu']}, {summary['set']}{note}",
             "", "| Shard | Container | Server | Load | Review | Total | Files | Failed | At most |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in rows:
        start = [f"{row[k]} s" if row[k] is not None else "warm" for k in ("server", "load")]
        lines.append(f"| {row['shard']} | {row['container']} s | {start[0]} | {start[1]} | {row['review']} s | "
                     f"{row['wall']} s | {row['files']} | {row['failed']} | ${row['dollars']:.4f} |")
    files = sum(r["files"] for r in rows)
    lines += ["", (f"{files} files, {sum(r['review'] for r in rows) / max(1, files):.1f} s of review for each, "
                  f"{sum(r['completion_tokens'] for r in rows)} tokens written. "
                  f"Building the image took {summary['build']} s. This run booked ${summary['booked']:.2f}.")]
    return "\n".join(lines)


def report(ledger):
    print(f"Booked by the trial so far: ${ledger.spent:.2f} of ${ledger.limit:.2f}.")
    now = datetime.now(timezone.utc)
    try:
        items = modal.Workspace.from_context().billing.report(start=now - timedelta(days=14), end=now, resolution="h")
        billed = sum(float(i.cost) for i in items if i.description == APP)
        print(f"Billed by Modal in the last 14 days for {APP}: ${billed:.2f}. The current hour is not in this figure.")
    except modal.exception.Error as error:  # The report may need another plan. The ledger does not depend on it.
        print(f"Modal gave no billing report ({type(error).__name__}).")


def main(argv=None):
    import budget

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("action", choices=["smoke", "full", "sample", "report"])
    parser.add_argument("--model", default="qwen3:14b")
    parser.add_argument("--gpu", default="A10")
    parser.add_argument("--set", choices=list(SETS), default="introduced-dev")
    parser.add_argument("--think", action="store_true", help="Let the model reason before it answers.")
    parser.add_argument("--samples", type=int, choices=(1, 3), default=3, help="Answers for each request.")
    parser.add_argument("--starts", type=int, default=3, choices=range(1, 6), help="Cold starts in a smoke run.")
    parser.add_argument("--bench", help="The folder that run.py fetch filled.")
    parser.add_argument("--code", help="A checkout with scorer and the benchmark runner.")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    ledger = budget.Ledger(modal.Dict.from_name(APP, create_if_missing=True))
    if args.action == "report":
        return report(ledger)
    budget.pick(args.model, args.gpu)
    try:
        budget.allow(args.set, action=args.action, model=args.model, think=args.think, samples=args.samples)
    except ValueError as error:
        parser.error(str(error))
    chosen = (MODEL, os.environ.get("TRIAL_GPU"), os.environ.get("TRIAL_ACTION"), THINK)
    if chosen != (args.model, args.gpu, args.action, args.think):
        parser.error("TRIAL_MODEL, TRIAL_GPU, TRIAL_ACTION and TRIAL_THINK must match the arguments.")
    if not (args.bench and args.code and args.out):
        parser.error("smoke, full and sample need --bench, --code and --out.")
    if args.action == "sample" and args.samples != 1:
        parser.error("sample needs --samples 1. Three long answers can pass the time limit of one case.")
    summary = trial(args, ledger)
    print(table(summary))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as page:
            page.write(table(summary) + "\n")


if __name__ == "__main__":
    main()
