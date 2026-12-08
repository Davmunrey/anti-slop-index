import json
import os


def load_settings():
    path = os.environ["APP_CONFIG"]
    with open(path, encoding="utf-8") as f:
        return json.load(f)
