from __future__ import annotations

from typing import Callable


def start_tray(on_show_window: Callable[[], None], on_check: Callable[[], None], on_toggle_startup: Callable[[], None], is_startup_enabled: Callable[[], bool], on_open_logs: Callable[[], None], on_exit: Callable[[], None]):
    try:
        import pystray
        from PIL import Image, ImageDraw
    except ImportError:
        return None

    def create_image():
        image = Image.new("RGB", (64, 64), color=(33, 150, 243))
        draw = ImageDraw.Draw(image)
        draw.rectangle((12, 12, 52, 52), outline="white", width=4)
        draw.line((20, 40, 28, 48, 44, 24), fill="white", width=4)
        return image

    def show_window(icon, item):
        on_show_window()

    def toggle_startup(icon, item):
        on_toggle_startup()
        icon.update_menu()

    def exit_app(icon, item):
        on_exit()
        icon.stop()

    icon = pystray.Icon(
        "wifi_route_manager",
        create_image(),
        "WiFi Manager",
        menu=pystray.Menu(
            pystray.MenuItem("显示窗口", show_window, default=True),
            pystray.MenuItem("立即检测", lambda icon, item: on_check()),
            pystray.MenuItem("打开日志目录", lambda icon, item: on_open_logs()),
            pystray.MenuItem(lambda item: f"开机启动：{'开' if is_startup_enabled() else '关'}", toggle_startup, checked=lambda item: is_startup_enabled()),
            pystray.MenuItem("退出", exit_app),
        ),
    )
    icon.run_detached()
    return icon
