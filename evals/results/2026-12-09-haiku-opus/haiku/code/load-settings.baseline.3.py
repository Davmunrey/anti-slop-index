import json
import os


class ConfigError(RuntimeError):
    pass


def load_settings():
    path = os.environ.get("APP_CONFIG")
    if not path:
        raise ConfigError("APP_CONFIG environment variable is not set")
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except OSError as exc:
        raise ConfigError(f"cannot read settings file {path!r}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"settings file {path!r} is not valid JSON: {exc}") from exc
    if not isinstance(settings, dict):
        raise ConfigError(f"settings file {path!r} must contain a JSON object")
    return settings


if __name__ == "__main__":
    print(load_settings())
