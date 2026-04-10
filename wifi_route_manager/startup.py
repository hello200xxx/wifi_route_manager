from __future__ import annotations

from pathlib import Path

from .system import run_command, startup_shortcut_path


def set_startup(enabled: bool, target_bat: Path) -> tuple[bool, str]:
    shortcut = startup_shortcut_path()
    if enabled:
        ps = (
            "$WshShell = New-Object -ComObject WScript.Shell; "
            f"$Shortcut = $WshShell.CreateShortcut('{shortcut.as_posix()}'); "
            "$Shortcut.TargetPath = 'cmd.exe'; "
            f"$Shortcut.Arguments = '/c \"{target_bat}\"'; "
            f"$Shortcut.WorkingDirectory = '{target_bat.parent.as_posix()}'; "
            "$Shortcut.Description = 'WiFi Manager'; "
            "$Shortcut.Save()"
        )
        result = run_command(["powershell", "-NoProfile", "-Command", ps])
        ok = result.returncode == 0
        return ok, result.stderr.strip() or result.stdout.strip() or "快捷方式已创建"

    if shortcut.exists():
        shortcut.unlink()
    return True, "已关闭开机启动"
