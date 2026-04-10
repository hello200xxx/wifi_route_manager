from __future__ import annotations

import ctypes
import locale
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DECODE_CANDIDATES = ("utf-8", "cp936", "gbk")
CREATE_NO_WINDOW = 0x08000000


@dataclass(slots=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str


def decode_output(raw: bytes) -> str:
    for encoding in DECODE_CANDIDATES:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    preferred = locale.getpreferredencoding(False) or "utf-8"
    try:
        return raw.decode(preferred, errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def run_command(command: Iterable[str] | str, use_shell: bool = False) -> CommandResult:
    popen_kwargs = {
        "shell": use_shell,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "check": False,
    }

    if hasattr(subprocess, "STARTUPINFO"):
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0
        popen_kwargs["startupinfo"] = startupinfo
        popen_kwargs["creationflags"] = CREATE_NO_WINDOW

    process = subprocess.run(command, **popen_kwargs)
    return CommandResult(
        returncode=process.returncode,
        stdout=decode_output(process.stdout),
        stderr=decode_output(process.stderr),
    )


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def startup_shortcut_path(app_name: str = "WiFi Manager.lnk") -> Path:
    startup_dir = Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    return startup_dir / app_name
