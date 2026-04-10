from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AppConfig:
    check_interval_seconds: int
    bad_default_gateway: str
    startup_enabled: bool
    notify_on_change: bool
    log_level: str


DEFAULT_CONFIG = {
    "check_interval_seconds": 5,
    "bad_default_gateway": "10.20.22.1",
    "startup_enabled": False,
    "notify_on_change": True,
    "log_level": "INFO",
}


def load_config(config_path: Path) -> AppConfig:
    data = dict(DEFAULT_CONFIG)
    if config_path.exists():
        data.update(json.loads(config_path.read_text(encoding="utf-8-sig")))
    return AppConfig(
        check_interval_seconds=max(1, int(data["check_interval_seconds"])),
        bad_default_gateway=str(data["bad_default_gateway"]).strip() or "10.20.22.1",
        startup_enabled=bool(data["startup_enabled"]),
        notify_on_change=bool(data["notify_on_change"]),
        log_level=str(data["log_level"]).strip().upper() or "INFO",
    )
