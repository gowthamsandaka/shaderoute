from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Any

import yaml

APP_ROOT = Path(__file__).resolve().parents[1]
CONFIG_ROOT = APP_ROOT / "config"
DATA_ROOT = Path("/data")


def load_yaml(name: str) -> dict[str, Any]:
    with (CONFIG_ROOT / name).open(encoding="utf-8") as stream:
        value = yaml.safe_load(stream)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {name}")
    return value


def load_settings() -> dict[str, Any]:
    return load_yaml("settings.yaml")


def load_routes() -> dict[str, Any]:
    value = load_yaml("routes.yaml")
    routes = value.get("routes")
    if not isinstance(routes, list) or not routes:
        raise ValueError("config/routes.yaml must contain at least one route")
    for route in routes:
        for field in ("trip_id", "from_label", "to_label", "from_lat", "from_lon", "to_lat", "to_lon"):
            if field not in route:
                raise ValueError(f"Route is missing {field}: {route}")
    return value


def configuration_fingerprint() -> str:
    digest = sha256()
    for name in ("routes.yaml", "settings.yaml"):
        digest.update(name.encode("utf-8"))
        digest.update((CONFIG_ROOT / name).read_bytes())
    return digest.hexdigest()
