import json
import os


def load_settings():
    path = os.environ.get("APP_CONFIG")
    if not path:
        raise RuntimeError("APP_CONFIG is not set")
    with open(path, encoding="utf-8") as f:
        return json.load(f)
