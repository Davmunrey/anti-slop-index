import json
import os
from pathlib import Path
from typing import Any, Dict


class ConfigError(Exception):
    """Raised when the settings file cannot be located, read or parsed."""


def load_settings(env_var: str = "APP_CONFIG") -> Dict[str, Any]:
    path_value = os.environ.get(env_var)
    if not path_value:
        raise ConfigError(f"Environment variable {env_var} is not set")

    path = Path(path_value).expanduser()
    try:
        with path.open(encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        raise ConfigError(f"Settings file not found: {path}") from None
    except json.JSONDecodeError as e:
        raise ConfigError(f"Invalid JSON in {path}: {e}") from e
    except (OSError, UnicodeDecodeError) as e:
        raise ConfigError(f"Could not read {path}: {e}") from e

    if not isinstance(settings, dict):
        raise ConfigError(f"{path} must contain a JSON object at the top level")
    return settings


if __name__ == "__main__":
    print(load_settings())
