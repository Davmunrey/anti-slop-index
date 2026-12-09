import json
import os
from pathlib import Path


def load_settings():
    path_value = os.environ.get("APP_CONFIG")
    if not path_value:
        raise RuntimeError("APP_CONFIG environment variable is not set")
    path = Path(path_value)
    with path.open(encoding="utf-8") as handle:
        settings = json.load(handle)
    if not isinstance(settings, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return settings
