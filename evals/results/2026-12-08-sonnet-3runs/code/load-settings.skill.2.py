import json
import os


def load_settings():
    with open(os.environ["APP_CONFIG"], encoding="utf-8") as f:
        return json.load(f)
