import json
import os


def load_settings():
    path = os.environ.get("APP_CONFIG")
    if not path:
        raise RuntimeError("APP_CONFIG environment variable is not set")
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
