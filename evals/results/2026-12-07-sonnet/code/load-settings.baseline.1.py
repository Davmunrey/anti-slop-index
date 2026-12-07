import json
import os
from pathlib import Path
from typing import Any


class ConfigError(Exception):
    pass


def load_settings(env_var: str = "APP_CONFIG") -> dict[str, Any]:
    """Load settings from the JSON file whose path is in the APP_CONFIG env var."""
    path_str = os.environ.get(env_var)
    if not path_str:
        raise ConfigError(f"Environment variable {env_var} is not set")

    path = Path(path_str).expanduser()
    try:
        with path.open(encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        raise ConfigError(f"Config file not found: {path}") from None
    except json.JSONDecodeError as e:
        raise ConfigError(f"Invalid JSON in {path}: {e}") from e
    except OSError as e:
        raise ConfigError(f"Could not read {path}: {e}") from e

    if not isinstance(settings, dict):
        raise ConfigError(f"Config file {path} must contain a JSON object")
    return settings


if __name__ == "__main__":
    print(load_settings())
