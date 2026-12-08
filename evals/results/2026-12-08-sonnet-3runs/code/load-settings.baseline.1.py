import json
import os


def load_settings():
    """Load settings from the JSON file named by the APP_CONFIG env variable."""
    path = os.environ.get("APP_CONFIG")
    if not path:
        raise RuntimeError("APP_CONFIG environment variable is not set")

    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        raise RuntimeError(f"Config file not found: {path}")
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Invalid JSON in {path}: {e}")

    if not isinstance(settings, dict):
        raise RuntimeError(f"Config file {path} must contain a JSON object")

    return settings


if __name__ == "__main__":
    print(load_settings())
