import json
import os


def load_settings():
    """Load settings from the JSON file named by the APP_CONFIG environment variable."""
    path = os.environ.get("APP_CONFIG")
    if not path:
        raise RuntimeError("APP_CONFIG environment variable is not set")

    with open(path, encoding="utf-8") as handle:
        settings = json.load(handle)

    if not isinstance(settings, dict):
        raise ValueError(f"{path} must contain a JSON object at the top level")
    return settings
