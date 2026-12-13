# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Measure a near-full team on loopback with a temporary database and fixed synthetic inputs."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scorer import console_http, console_reports, console_store  # noqa: E402


def require(result, reason):
    if not result:
        raise RuntimeError(reason)


def populate(store, key):
    change = dict(status="modified", summary="Changed a source file.",
                  check="Test normal and failing inputs.")
    files = [dict(file=f"checkout/file-{i}.ts", status="passed", findings=[], change=change) for i in range(512)]
    raw = dict(base="a" * 40, head="b" * 40, status="passed", limited=False, files=files,
               context=dict(limited=False, examples=0, removed_examples=0),
               removed=0, unscanned=0, finding_count=0, incomplete_count=0)
    report = console_reports.summarize(raw)
    for count in range(console_store.MAX_REVIEWS):
        try:
            store.request(key, "import", dict(repo=f"repo{count}", label="History", report=report))
        except ValueError as error:
            require("storage is full" in str(error), "Unexpected import failure")
            return count
    raise RuntimeError("The test did not reach the byte limit")


def snapshot(port, key):
    start = time.perf_counter()
    digest = hashlib.sha256()
    size = 0
    with closing(HTTPConnection("127.0.0.1", port, timeout=15)) as conn:
        conn.set_debuglevel(0)
        headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
        conn.request("POST", "/api/state", b"{}", headers)
        with conn.getresponse() as reply:
            require(reply.status == 200 and reply.getheader("Cache-Control") == "no-store", "Read failed")
            for chunk in iter(lambda: reply.read(65536), b""):
                digest.update(chunk)
                size += len(chunk)
            require(size == int(reply.getheader("Content-Length")), "Short read")
    return digest.digest(), size, round((time.perf_counter() - start) * 1000, 1)


def exercise(path, key, clients):
    with console_http.make_server("127.0.0.1", 0, path) as server:
        worker = threading.Thread(target=server.serve_forever, args=(.02,), daemon=True)
        worker.start()
        try:
            with ThreadPoolExecutor(max_workers=clients) as workers:
                pending = [workers.submit(snapshot, server.server_port, key) for _ in range(clients)]
                return [item.result() for item in pending]
        finally:
            server.shutdown()
            worker.join(2)


def main():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "capacity.sqlite3"
        store = console_store.Store(path)
        key = store.create_team("Capacity")
        count = populate(store, key)
        with closing(sqlite3.connect(path)) as db:
            rows, stored = db.execute("SELECT COUNT(*), SUM(LENGTH(report)) FROM reviews").fetchone()
            require(rows == count, "Unexpected number of stored reviews")
            require(.95 * console_store.MAX_TOTAL <= stored <= console_store.MAX_TOTAL, "Wrong storage boundary")
        initial = exercise(path, key, 1)[0]
        reads = exercise(path, key, 4)
        last = exercise(path, key, 1)[0]
        require(initial[1] >= stored and all(item[:2] == initial[:2] for item in reads + [last]),
                "Different snapshot after concurrent reads or restart")
        with closing(sqlite3.connect(path)) as db:
            require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "Database integrity check failed")
        result = dict(reviews=count, summary_bytes=stored, response_bytes=initial[1],
                      read_ms=[item[2] for item in reads], restart_ms=last[2], identical=True)
        if sys.platform in ("darwin", "linux"):
            import resource
            unit = 1024 ** (2 if sys.platform == "darwin" else 1)
            result["process_peak_mib"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / unit, 1)
        print(json.dumps(result))


if __name__ == "__main__":
    main()
