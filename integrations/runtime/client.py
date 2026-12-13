# SPDX-License-Identifier: Apache-2.0
"""Read the trusted test plan on stdin and send requests to this container only."""
import http.client
import json
import socket
import sys
import time


def ready():
    deadline = time.monotonic() + 4
    while True:
        try:
            with socket.create_connection(('127.0.0.1', 8080), timeout=0.25):
                return
        except ConnectionRefusedError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.05)


def distinct(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def normalized(data):
    return json.dumps(data, sort_keys=True, allow_nan=False)


def check(test):
    client = http.client.HTTPConnection('127.0.0.1', 8080, timeout=1)
    try:
        body = normalized(test['body']).encode() if 'body' in test else None
        client.request(test['method'], test['path'], body, {'Content-Type': 'application/json'})
        response = client.getresponse()
        match = True
        if 'json' in test:
            raw = response.read(65537)
            if len(raw) > 65536:
                raise ValueError
            try:
                match = normalized(json.loads(raw, object_pairs_hook=distinct)) == normalized(test['json'])
            except (UnicodeError, ValueError):
                match = False
        return {'status': response.status, 'body': match}
    finally:
        client.close()


if __name__ == '__main__':
    ready()
    print(json.dumps([check(item) for item in json.load(sys.stdin)]))
