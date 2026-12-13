# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise only our embedded console with three disposable teams and a fixed workload."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from http.client import HTTPConnection, HTTPException
import json
import math
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scorer import console_http, console_reports, console_store  # noqa: E402

REPORT = json.loads((ROOT / "examples/console/shipping.json").read_text(encoding="utf-8"))


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


@contextmanager
def serve(path):
    with console_http.make_server("127.0.0.1", 0, path) as server:
        worker = threading.Thread(target=server.serve_forever, args=(.02,), daemon=True)
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join(2)


def team(store, number):
    name = f"team{number}"
    owner = store.create_team(name)
    viewer = store.request(owner, "key", {"label": "reader", "role": "viewer"})["key"]
    retired = store.request(owner, "key", {"label": "retired", "role": "reviewer"})["key"]
    state = store.request(owner, "state", {})
    old = next(k["id"] for k in state["keys"] if k["label"] == "retired")
    store.request(owner, "revoke", {"id": old})
    seed = {"repo": name + "/base", "label": "seed", "report": REPORT}
    item = store.request(owner, "import", seed, normalize_report=console_reports.summarize)
    return dict(name=name, owner=owner, reader=viewer, retired=retired, seed=seed, item=item)


def request(port, key, action, data):
    with closing(HTTPConnection("127.0.0.1", port, timeout=12)) as conn:
        conn.set_debuglevel(0)
        if action == "health":
            conn.request("GET", "/health")
        else:
            headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
            conn.request("POST", "/api/" + action, json.dumps(data).encode(), headers)
        with conn.getresponse() as reply:
            raw = reply.read()
            check(reply.getheader("Cache-Control") == "no-store", "Missing cache policy")
            check(key.encode() not in raw, "Key in response")
            if reply.status == 503:
                check(reply.getheader("Retry-After") == "1", "Missing retry interval")
            return reply.status, json.loads(raw)


def verify_state(data, name):
    check(data["team"] == name and data["role"] == "viewer" and not data["keys"], "Wrong team or role")
    rows = data["reviews"]
    check(all(r["repo"].startswith(name + "/") and r["decision"] == "open" for r in rows),
          "Unexpected team data or decision")
    repos = {r["repo"] for r in rows}
    check(len(repos) == len(rows), "Repeated import created a duplicate")
    return repos


@contextmanager
def busy_counts():
    """Count 503 attempts in this load phase before the client can see the reply."""
    counts = Counter()
    lock = threading.Lock()
    original = console_http._Handler._error

    def observe(handler, status, message):
        if status == 503:
            # All three paths send the same public error. Only SQLite replies
            # inside an OperationalError handler. Never retain the exception.
            if isinstance(handler, console_http._BusyHandler):
                source = "admission"
            elif isinstance(sys.exc_info()[1], sqlite3.OperationalError):
                source = "sqlite"
            else:
                source = "store_slot"
            with lock:
                counts[source] += 1
        return original(handler, status, message)

    with patch.object(console_http._Handler, "_error", observe):
        yield counts


def phase(port, teams, name, clients, cycles):
    # Per cycle: distinct import, read, duplicate, denied decision, revoked read, invalid input, health, read.
    barrier = threading.Barrier(clients, timeout=10)

    def simulate(index):
        info = teams[index % len(teams)]
        timings, counts, saved = [], Counter(), set()
        barrier.wait()
        for turn in range(cycles):
            repo = f'{info["name"]}/{name}-{index}-{turn}'
            calls = [
                ("owner", "import", dict(info["seed"], repo=repo), 200),
                ("reader", "state", {}, 200),
                ("owner", "import", info["seed"], 200),
                ("reader", "decision", dict(info["item"], decision="accepted"), 401),
                ("retired", "state", {}, 401),
                ("owner", "import", {}, 400),
                ("reader", "health", {}, 200),
                ("reader", "state", {}, 200),
            ]
            for step, (role, action, body, expected) in enumerate(calls):
                before = time.perf_counter()
                try:
                    status, payload = request(port, info[role], action, body)
                except (OSError, HTTPException):
                    counts["disconnected"] += 1
                    continue
                counts[str(status)] += 1
                if status == 503:
                    continue
                check(status == expected, f"Unexpected response for {action} ({status})")
                timings.append((time.perf_counter() - before) * 1000)
                if step == 0:
                    check(type(payload["id"]) is int, "No receipt")
                    saved.add(repo)
                elif step == 2:
                    check(payload == info["item"], "Duplicate receipt changed")
                elif action == "state" and status == 200:
                    verify_state(payload, info["name"])
                elif action == "health":
                    check(payload == {"ok": True}, "Health failed")
        return counts, timings, saved

    start = time.perf_counter()
    with busy_counts() as busy, ThreadPoolExecutor(max_workers=clients) as workers:
        results = list(workers.map(simulate, range(clients)))
    elapsed = time.perf_counter() - start
    counts, latencies, saved = Counter(), [], set()
    for subtotal, values, names in results:
        counts.update(subtotal)
        latencies.extend(values)
        saved.update(names)
    latencies.sort()
    percentiles = {f"p{p}": round(latencies[math.ceil(p * len(latencies) / 100) - 1], 2)
                   for p in (50, 95, 99) if latencies}
    return dict(phase=name, clients=clients, requests=sum(counts.values()), responses=dict(counts),
                busy_attempts=dict(busy),
                completed_per_second=round(len(latencies) / elapsed, 1), latency_ms=percentiles), saved


def exit_status(results):
    """The cloud launcher captures stdout. Keep failures visible on stderr."""
    phases = []
    for row in results["phases"]:
        attempts = row["busy_attempts"]
        phases.append({"phase": row["phase"], "503": row["responses"].get("503", 0),
                       "disconnected": row["responses"].get("disconnected", 0),
                       "busy_attempts": {key: attempts.get(key, 0) for key in ("admission", "store_slot", "sqlite")}})
    if results["restart"] and not any(row["disconnected"] or row["503"] for row in phases):
        return 0
    summary = {key: results[key] for key in ("stored", "receipts", "restart")}
    print(json.dumps(dict(summary, phases=phases)), file=sys.stderr)
    return 1


def main():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "load.sqlite3"
        store = console_store.Store(path)
        teams = [team(store, i) for i in range(3)]
        expected = {info["seed"]["repo"] for info in teams}
        phases = []
        with serve(path) as port:
            for name, clients, cycles in [("steady", 6, 3), ("burst", 24, 3), ("recovery", 6, 2)]:
                stats, saved = phase(port, teams, name, clients, cycles)
                expected.update(saved)
                phases.append(stats)
        with serve(path) as port:
            observed = set()
            for info in teams:
                status, state = request(port, info["reader"], "state", {})
                check(status == 200, "Restart failed")
                observed.update(verify_state(state, info["name"]))
        with closing(sqlite3.connect(path)) as db:
            check(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "Database integrity check failed")
            check(not db.execute("PRAGMA foreign_key_check").fetchall(), "Orphaned rows")
        results = dict(phases=phases, stored=len(observed), receipts=len(expected), restart=expected == observed)
        if sys.platform in ("darwin", "linux"):
            import resource
            unit = 1024 ** (2 if sys.platform == "darwin" else 1)
            results["process_peak_mib"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / unit, 1)
        print(json.dumps(results, indent=2))
        return exit_status(results)


if __name__ == "__main__":
    sys.exit(main())
