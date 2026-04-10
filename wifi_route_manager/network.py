from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

from .system import run_command


@dataclass(slots=True)
class DefaultRoute:
    network: str
    netmask: str
    gateway: str
    interface: str
    metric: int


def parse_default_routes(output: str) -> List[DefaultRoute]:
    routes: List[DefaultRoute] = []
    in_active_routes = False

    for line in output.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("Active Routes:"):
            in_active_routes = True
            continue
        if stripped.startswith("Persistent Routes:"):
            break
        if not in_active_routes:
            continue
        if stripped.startswith("Network Destination"):
            continue
        if not re.match(r"^0\.0\.0\.0\s+0\.0\.0\.0\s+", stripped):
            continue

        parts = re.split(r"\s+", stripped)
        if len(parts) < 5:
            continue

        try:
            metric = int(parts[4])
        except ValueError:
            continue

        routes.append(
            DefaultRoute(
                network=parts[0],
                netmask=parts[1],
                gateway=parts[2],
                interface=parts[3],
                metric=metric,
            )
        )

    return routes


def get_default_routes() -> List[DefaultRoute]:
    result = run_command(["route", "print", "0.0.0.0"])
    return parse_default_routes(result.stdout)


def get_default_routes_from_file(sample_path: Path) -> List[DefaultRoute]:
    return parse_default_routes(sample_path.read_text(encoding="utf-8-sig"))


def has_bad_default_route(routes: List[DefaultRoute], bad_gateway: str) -> bool:
    return any(route.gateway == bad_gateway for route in routes)


def delete_default_route(gateway: str) -> tuple[bool, str]:
    result = run_command(["route", "delete", "0.0.0.0", "mask", "0.0.0.0", gateway])
    success = result.returncode == 0
    message = result.stdout.strip() or result.stderr.strip()
    return success, message
