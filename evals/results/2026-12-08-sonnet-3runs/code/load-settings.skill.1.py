import json
import os


def load_settings():
    with open(os.environ["APP_CONFIG"]) as f:
        return json.load(f)
