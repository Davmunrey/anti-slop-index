import json
import os


class ConfigError(Exception):
    """Raised when the settings file cannot be located, read or parsed."""


def load_settings(env_var="APP_CONFIG"):
    """Load settings from the JSON file whose path is in the given environment variable."""
    path = os.environ.get(env_var)
    if not path:
        raise ConfigError(f"Environment variable {env_var} is not set")

    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except OSError as e:
        raise ConfigError(f"Cannot read settings file {path}: {e.strerror}") from e
    except json.JSONDecodeError as e:
        raise ConfigError(f"Settings file {path} is not valid JSON: {e}") from e

    if not isinstance(settings, dict):
        raise ConfigError(
            f"Settings file {path} must contain a JSON object, "
            f"not {type(settings).__name__}"
        )
    return settings


if __name__ == "__main__":
    print(json.dumps(load_settings(), indent=2))
