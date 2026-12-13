# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Private GitHub App for one explicitly selected repository on GitHub.com."""
import argparse
import asyncio
import base64
import hashlib
import hmac
import html
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOOK = "/github/events"
LIMIT = 2 * 1024 * 1024
MARKER = "<!-- anti-slop-app:v1 -->"
SHA = re.compile("[a-f0-9]{40}")
REPO = re.compile(r"[A-Za-z0-9-]+/(?!\.\.?$)[A-Za-z0-9_.-]+")
ACTIONS = ("opened", "synchronize", "reopened", "ready_for_review")


def positive(value):
    if type(value) is not int or not 1 <= value < 2**63:
        raise ValueError
    return value


def event(raw, signature, kind, secret, allowed):
    """Authenticate the original bytes before inspecting the payload or selecting an installation."""
    digest = "sha256=" + hmac.new(secret, raw, "sha256").hexdigest()
    if not signature.isascii() or not hmac.compare_digest(signature, digest):
        raise PermissionError
    if kind != "pull_request":
        return None
    data = json.loads(raw.decode("utf-8"))
    if data["action"] not in ACTIONS or data["repository"]["full_name"] != allowed:
        return None
    pr = data["pull_request"]
    number, repo = positive(data["number"]), positive(data["repository"]["id"])
    base, head = pr["base"]["sha"], pr["head"]["sha"]
    if (pr["state"] != "open" or positive(pr["number"]) != number or positive(pr["base"]["repo"]["id"]) != repo
            or not SHA.fullmatch(head) or not SHA.fullmatch(base) or not REPO.fullmatch(allowed)):
        raise ValueError
    return dict(name=allowed, repo=repo, number=number, head=head, base=base,
                installation=positive(data["installation"]["id"]))


def api(path, method="GET", token=None, data=None):
    """Fixed host, no redirects and no automatic write retries."""
    headers = {"User-Agent": "anti-slop-app", "Accept": "application/vnd.github+json",
               "Content-Type": "application/json", "X-GitHub-Api-Version": "2026-03-10"}
    if token:
        headers["Authorization"] = "Bearer " + token
    conn = http.client.HTTPSConnection("api.github.com", timeout=15)
    try:
        conn.request(method, path, None if data is None else json.dumps(data), headers)
        reply = conn.getresponse()
        if reply.status not in (200, 201):
            raise OSError("GitHub request failed.")
        raw = reply.read(8 * 1024 * 1024 + 1)
        if len(raw) > 8 * 1024 * 1024:
            raise ValueError
        return json.loads(raw)
    finally:
        conn.close()


def run_tool(name, data=b"", *, key=None):
    """Fixed Linux executables and argument vectors. Only a trusted local key path may vary."""
    git = ("/usr/bin/git", "--no-optional-locks", "-C", str(ROOT))
    commands = {"revision": (*git, "rev-parse", "HEAD"),
                "changes": (*git, "status", "--porcelain", "--untracked-files=all", "--",
                            "scorer", "integrations/github-app"),
                "sign": ("/usr/bin/openssl", "dgst", "-sha256", "-sign", key),
                "scan": (sys.executable, "-I", "-B", str(HERE / "app.py"), "_scan")}

    async def execute():
        pipe = asyncio.subprocess.PIPE
        child = await asyncio.create_subprocess_exec(*commands[name], stdin=pipe, stdout=pipe,
                                                     stderr=asyncio.subprocess.DEVNULL,
                                                     env={"PATH": os.environ["PATH"]})
        try:
            output, _ = await asyncio.wait_for(child.communicate(data), 2500 if name == "scan" else 10)
        finally:
            if child.returncode is None:
                child.kill()
                await child.wait()
        if child.returncode:
            raise OSError("Local app command failed.")
        return output

    return asyncio.run(execute())


def installation_token(config, job, write):
    def encode(data):
        return base64.urlsafe_b64encode(data).rstrip(b"=")
    now = int(time.time())
    claims = {"iat": now - 60, "exp": now + 480, "iss": str(config["id"])}
    message = encode(b'{"alg":"RS256","typ":"JWT"}') + b"." + encode(json.dumps(claims).encode())
    signed = run_tool("sign", message, key=config["key"])
    jwt = (message + b"." + encode(signed)).decode("ascii")
    permissions = {"pull_requests": "write"} if write else {"contents": "read", "pull_requests": "read"}
    result = api(f'/app/installations/{job["installation"]}/access_tokens', "POST", jwt,
                 {"repository_ids": [job["repo"]], "permissions": permissions})
    if not re.fullmatch(r"[!-~]{1,8192}", result["token"]):
        raise ValueError
    return result["token"]


class StaleReview(ValueError):
    """The event names an obsolete head or base. Only a newer event can fix that."""


def current(pr, job):
    return (pr["state"] == "open" and pr["head"]["sha"] == job["head"]
            and pr["base"]["sha"] == job["base"] and pr["base"]["repo"]["id"] == job["repo"])


def inspect(job, fixture=None):
    """The live scanner runs in a child with a read-only token and no publisher configuration."""
    sys.path.insert(0, str(ROOT))
    try:
        from scorer import pr_bot
    finally:
        sys.path.pop(0)
    budget = pr_bot.ReadBudget()
    path = f'pulls/{job["number"]}'

    def get(route):
        obj = fixture[route] if fixture is not None else budget.get(route)
        if route == path and not current(obj, job):
            raise StaleReview
        return obj

    callbacks = {} if fixture is not None else {"read_many": pr_bot.read_texts, "read_large": budget.raw}
    report = pr_bot.scan(get, job["number"], with_context=True, expected=job["head"], calls=budget.calls,
                         deadline=time.monotonic() + 2400, **callbacks)
    body = pr_bot.render(report, job["number"], job["name"])
    # The pinned renderer also serves Actions. The App has no check run, summary or slash command.
    body = body.split("\nRequest another review with ", 1)[0].rstrip()
    body = body.replace(pr_bot.MARKER, MARKER, 1).replace("**Automated check blocked.**", "**Review required.**")
    # Match whole notices only. A path can contain the same words.
    body = re.sub(r"^See the Actions summary for the remaining changes and suggested checks\.$",
                  "Inspect the remaining changes in the PR diff.", body, flags=re.M)
    body = re.sub(r"^(Showing \d+ of \d+ paths\.) See the Actions summary for the full list\.$",
                  r"\1 Inspect the remaining paths locally.", body, flags=re.M)
    body = re.sub(r"^(Showing \d+ of \d+ import paths\.) See the Actions summary for details\.$",
                  r"\1 Check importers locally with the `--impact` option of `slop-code compare`.", body, flags=re.M)
    body = re.sub(r"^Showing (\d+) here\. Unless truncated, the Actions summary lists all (\d+) suggestions\.$",
                  r"Showing \1 of \2 suggestions. Run `slop-code verify` on the changed files locally.", body, flags=re.M)
    return {"head": report["sha"], "base": report["base"], "body": body}


def pinned(revision):
    """Require a clean, trusted deployment at the operator's pinned revision."""
    if not SHA.fullmatch(revision):
        raise ValueError
    if run_tool("revision").strip() != revision.encode() or run_tool("changes"):
        raise ValueError("Deploy a clean checkout at the pinned revision.")


def process(config, job):
    pinned(config["revision"])
    token = installation_token(config, job, False)
    report = json.loads(run_tool("scan", json.dumps([job, token]).encode()))
    if report == {"stale": True}:
        return
    if (report["head"] != job["head"] or report["base"] != job["base"]
            or not report["body"].startswith(MARKER) or len(report["body"].encode()) > 60000):
        raise ValueError
    publish(config, job, report["body"])


def publish(config, job, body):
    token = installation_token(config, job, True)
    prefix = f'/repos/{job["name"]}'
    path = prefix + f'/issues/{job["number"]}/comments'
    for page in range(1, 11):
        comments = api(f"{path}?per_page=100&page={page}", token=token)
        previous = next((c for c in comments if c["user"]["type"] == "Bot"
                         and c["user"]["login"] == config["slug"] + "[bot]"
                         and (c["body"] or "").startswith(MARKER)), None)
        if previous or len(comments) < 100:
            break
    else:
        raise ValueError("Too many comments.")
    if not current(api(prefix + f'/pulls/{job["number"]}', token=token), job):
        return
    if previous is None:
        api(path, "POST", token, {"body": body})
    elif previous["body"] != body:
        api(prefix + f'/issues/comments/{positive(previous["id"])}', "PATCH", token, {"body": body})


def demo():
    raw = (HERE / "event.json").read_bytes()
    secret = secrets.token_bytes(32)
    signature = "sha256=" + hmac.new(secret, raw, "sha256").hexdigest()
    job = event(raw, signature, "pull_request", secret, "example/checkout")
    data = b'{"fee": 399, "fee": 0}'
    blob = hashlib.new("sha1", b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest()
    fixture = {"pulls/7": dict(json.loads(raw)["pull_request"], changed_files=1),
               "pulls/7/files?per_page=100": [{"filename": "fees.json", "sha": blob, "status": "added"}],
               "git/blobs/" + blob: {"encoding": "base64", "content": base64.b64encode(data).decode()}}
    print(inspect(job, fixture)["body"])


def enqueue(db, delivery, raw, job):
    """Keep only the routing fields and revisions. Delivery IDs are outside the signed body."""
    digest = hashlib.sha256(raw).hexdigest()
    with db:
        db.execute("DELETE FROM jobs WHERE payload IS NULL AND created < ?", (time.time() - 86400,))
        if db.execute("SELECT 1 FROM jobs WHERE delivery=? OR digest=?", (delivery, digest)).fetchone():
            return 204
        if db.execute("SELECT count(*) FROM jobs WHERE payload IS NOT NULL").fetchone()[0] >= 32:
            return 503
        db.execute("INSERT INTO jobs VALUES (?,?,?,?)", (delivery, digest, json.dumps(job), time.time()))
        return 202


def queue(path):
    db = sqlite3.connect(path, timeout=2)
    db.execute("CREATE TABLE IF NOT EXISTS jobs (delivery TEXT PRIMARY KEY, digest TEXT UNIQUE, "
               "payload TEXT, created REAL)")
    return db


def consume(db, config):
    row = db.execute("SELECT delivery,payload FROM jobs WHERE payload IS NOT NULL ORDER BY rowid LIMIT 1").fetchone()
    if not row:
        return False
    delivery, payload = row
    try:
        job = json.loads(payload)
        if job["name"] != config["repo"]:
            raise ValueError
        process(config, job)
    except Exception:
        # A delivery may be manually redelivered. No exception, source or credential goes into the log.
        with db:
            db.execute("DELETE FROM jobs WHERE delivery=?", (delivery,))
        print("Review failed. Check configuration and redeliver " + delivery, file=sys.stderr, flush=True)
    else:
        with db:
            db.execute("UPDATE jobs SET payload=NULL,created=? WHERE delivery=?", (time.time(), delivery))
    return True


def worker(path, config):
    db = queue(path)
    while True:
        if not consume(db, config):
            time.sleep(0.5)


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass  # The private registration callback contains a one-time code.

    def reply(self, status, text=""):
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'; form-action https://github.com")
        self.end_headers()
        self.wfile.write(body)


class Receiver(Handler):
    def header(self, name):
        value, = self.headers.get_all(name, [])
        return value

    def receive(self):
        if self.path != HOOK:
            return 404
        if "Transfer-Encoding" in self.headers or self.headers.get_content_type() != "application/json":
            return 400
        size = self.header("Content-Length")
        if not re.fullmatch("[0-9]{1,9}", size) or not 1 <= int(size) <= LIMIT:
            return 413
        raw = self.rfile.read(int(size))
        delivery = self.header("X-GitHub-Delivery")
        if len(raw) != int(size) or not re.fullmatch(r"[a-fA-F0-9-]{36}", delivery):
            return 400
        config = self.server.config
        job = event(raw, self.header("X-Hub-Signature-256"), self.header("X-GitHub-Event"),
                    config["webhook_secret"].encode(), config["repo"])
        if job is None:
            return 204
        return enqueue(self.server.db, delivery, raw, job)

    def do_POST(self):
        try:
            status = self.receive()
        except PermissionError:
            status = 403
        except (KeyError, TypeError, ValueError, RecursionError):
            status = 400
        except sqlite3.Error:
            status = 503
        self.reply(status)


def manifest(origin, port):
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]{1,5})?", origin):
        raise ValueError("Provide the public HTTPS origin without a trailing slash.")
    data = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    data.update(hook_attributes={"url": origin + HOOK, "active": True},
                redirect_url=f"http://127.0.0.1:{port}/complete")
    return data


def complete(path, state, directory):
    url = urlsplit(path)
    params = parse_qs(url.query, max_num_fields=4)
    code, = params["code"]
    provided, = params["state"]
    if (url.path != "/complete" or not re.fullmatch(r"[a-zA-Z0-9_-]{1,256}", code)
            or not provided.isascii() or not hmac.compare_digest(provided, state)):
        raise ValueError
    response = api(f"/app-manifests/{code}/conversions", "POST")
    config = {k: response[k] for k in ("id", "slug", "webhook_secret")}
    if not re.fullmatch("[a-zA-Z0-9-]+", config["slug"]):
        raise ValueError
    directory.mkdir(mode=0o700)
    for name, value in (("app.json", json.dumps(config)), ("private.pem", response["pem"])):
        with open(directory / name, "x", encoding="utf-8",
                  opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
            stream.write(value)
    return config["slug"]


class Registration(Handler):
    def do_GET(self):
        server = self.server
        if self.headers.get("Host") != f"127.0.0.1:{server.server_port}":
            return self.reply(403)
        if self.path == "/start/" + server.state:
            return self.reply(200, server.form)
        try:
            slug = complete(self.path, server.state, server.directory)
        except (KeyError, ValueError, TypeError, OSError, http.client.HTTPException):
            return self.reply(400, "Registration did not complete.")
        server.done = True
        self.reply(200, f'Registration saved locally. Start the server, then '
                        f'<a href="https://github.com/apps/{slug}/installations/new">install the private app</a> '
                        'on the selected GitHub repository.')


def register(args):
    if args.config.exists() or (args.org and not re.fullmatch("[A-Za-z0-9-]+", args.org)):
        raise ValueError("Use a new private directory and a valid organization name.")
    with HTTPServer(("127.0.0.1", 0), Registration) as server:
        server.state = secrets.token_urlsafe(32)
        server.directory = args.config
        data = html.escape(json.dumps(manifest(args.origin, server.server_port)))
        owner = f"organizations/{args.org}" if args.org else "settings"
        target = f"https://github.com/{owner}/apps/new?state={server.state}"
        server.form = (f'<form method="post" action="{target}"><input type="hidden" name="manifest" '
                       f'value="{data}"><button>Register a private Anti-Slop app on GitHub</button></form>')
        server.done, server.timeout = False, 2
        print(f"Open http://127.0.0.1:{server.server_port}/start/{server.state}", flush=True)
        deadline = time.monotonic() + 3600
        while not server.done:
            if time.monotonic() >= deadline:
                raise TimeoutError
            server.handle_request()


def serve(args):
    pinned(args.revision)
    config = json.loads((args.config / "app.json").read_text(encoding="utf-8"))
    positive(config["id"])
    if (not REPO.fullmatch(args.repo) or not re.fullmatch("[a-zA-Z0-9-]+", config["slug"])
            or not isinstance(config["webhook_secret"], str) or len(config["webhook_secret"]) < 16):
        raise ValueError("Check app credentials and select one owner/repository.")
    key = args.config / "private.pem"
    if not key.is_file():
        raise ValueError
    config.update(key=str(key.resolve()), revision=args.revision, repo=args.repo)
    with HTTPServer(("127.0.0.1", args.port), Receiver) as server:
        server.config, server.db = config, queue(args.db)
        thread = threading.Thread(target=worker, args=(args.db, config), daemon=True)
        thread.start()
        server.timeout = 1
        while thread.is_alive():
            server.handle_request()
        raise RuntimeError("Worker stopped. Check storage.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="Scan a signed in-memory example offline.")
    reg = sub.add_parser("register", help="Start a temporary local registration form.")
    reg.add_argument("--origin", required=True)
    reg.add_argument("--org")
    reg.add_argument("--config", type=Path, required=True)
    service = sub.add_parser("serve", help="Receive signed GitHub.com events behind an HTTPS proxy.")
    service.add_argument("--repo", required=True)
    service.add_argument("--revision", required=True)
    service.add_argument("--config", type=Path, required=True)
    service.add_argument("--db", type=Path, required=True)
    service.add_argument("--port", type=int, default=8790)
    args = parser.parse_args()
    if args.command == "demo":
        return demo()
    if ROOT in args.config.resolve().parents or args.config.resolve() == ROOT:
        raise ValueError("Store credentials outside the checkout.")
    os.umask(0o077)
    if args.command == "register":
        return register(args)
    serve(args)


if __name__ == "__main__":
    if sys.argv[1:] == ["_scan"]:
        task, reader = json.load(sys.stdin)
        os.environ.update(GITHUB_REPOSITORY=task["name"], GH_TOKEN=reader, ANTI_SLOP_AST="1")
        try:
            print(json.dumps(inspect(task)))
        except StaleReview:
            print(json.dumps({"stale": True}))
    else:
        main()
