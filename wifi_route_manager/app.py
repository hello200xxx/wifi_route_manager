from __future__ import annotations

import argparse
import os
import threading
from pathlib import Path

from .config import AppConfig, load_config
from .logging_utils import setup_logging
from .network import delete_default_route, get_default_routes, get_default_routes_from_file, has_bad_default_route
from .startup import set_startup
from .system import is_admin
from .tray import start_tray
from .ui import StatusWindow, TkTextHandler


class WifiRouteManagerApp:
    def __init__(self, base_dir: Path, config: AppConfig, sample_route_file: Path | None = None, dry_run: bool = False, window: StatusWindow | None = None):
        self.base_dir = base_dir
        self.config = config
        self.logger = setup_logging(base_dir / "logs", config.log_level)
        self.stop_event = threading.Event()
        self.startup_enabled = config.startup_enabled
        self.run_bat = base_dir / "run_wifi_manager.bat"
        self.sample_route_file = sample_route_file
        self.dry_run = dry_run
        self.window = window
        self.tray_icon = None
        self._last_status_text: str | None = None
        self._last_route_signature: tuple[str, tuple[str, ...]] | None = None

        if self.window:
            handler = TkTextHandler(self.window)
            formatter = self.logger.handlers[0].formatter if self.logger.handlers else None
            if formatter:
                handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def get_routes(self) -> list:
        if self.sample_route_file:
            self.logger.info("测试模式：使用样本路由文件 %s", self.sample_route_file)
            return get_default_routes_from_file(self.sample_route_file)
        return get_default_routes()

    def evaluate_routes(self) -> tuple[str, list]:
        routes = self.get_routes()
        if len(routes) == 1:
            return "single", routes
        if len(routes) > 2:
            return "too_many", routes
        if len(routes) == 2 and has_bad_default_route(routes, self.config.bad_default_gateway):
            return "delete_bad", routes
        if len(routes) == 2:
            return "dual_without_bad", routes
        return "other", routes

    def update_status(self, text: str) -> None:
        if text == self._last_status_text:
            return
        self._last_status_text = text
        if self.window:
            self.window.set_status(text)

    def log_route_state_if_changed(self, state: str, routes: list) -> None:
        gateways = tuple(route.gateway for route in routes)
        signature = (state, gateways)
        if signature == self._last_route_signature:
            return
        self._last_route_signature = signature
        self.logger.info("检测到默认路由 %s 条: %s", len(routes), list(gateways))

    def fix_routes(self) -> None:
        state, routes = self.evaluate_routes()
        self.log_route_state_if_changed(state, routes)

        if state == "single":
            self.update_status("默认路由正常：1 条")
            return
        if state == "too_many":
            self.update_status("默认路由异常：超过 2 条")
            self.logger.warning("默认路由超过 2 条，跳过处理")
            return
        if state == "dual_without_bad":
            self.update_status("双默认路由，但未命中坏网关")
            self.logger.info("检测到双默认路由，但未命中坏网关 %s，跳过处理", self.config.bad_default_gateway)
            return
        if state != "delete_bad":
            self.update_status("当前默认路由状态无需处理")
            return

        self.update_status(f"命中坏路由：{self.config.bad_default_gateway}")

        if self.dry_run or self.sample_route_file:
            self.logger.info("测试模式：命中删除条件，将删除坏默认路由 %s（未实际执行）", self.config.bad_default_gateway)
            return

        if not is_admin():
            self.logger.error("当前不是管理员权限，无法删除坏默认路由 %s", self.config.bad_default_gateway)
            return

        success, message = delete_default_route(self.config.bad_default_gateway)
        if success:
            self.update_status(f"已删除坏路由：{self.config.bad_default_gateway}")
            self.logger.info("已删除坏默认路由: gateway=%s", self.config.bad_default_gateway)
            self._last_route_signature = None
        else:
            self.update_status(f"删除失败：{self.config.bad_default_gateway}")
            self.logger.error("删除坏默认路由失败: gateway=%s detail=%s", self.config.bad_default_gateway, message)

    def check_once(self) -> None:
        self.fix_routes()

    def monitor_loop(self) -> None:
        self.update_status(f"正在监控，坏网关={self.config.bad_default_gateway}")
        self.logger.info("开始监控默认路由，坏网关=%s", self.config.bad_default_gateway)
        while not self.stop_event.is_set():
            try:
                self.check_once()
            except Exception as exc:
                self.update_status("监控异常，请查看日志")
                self.logger.exception("监控过程中发生异常: %s", exc)
            self.stop_event.wait(self.config.check_interval_seconds)

    def toggle_startup(self) -> None:
        self.startup_enabled = not self.startup_enabled
        success, message = set_startup(self.startup_enabled, self.run_bat)
        if not success:
            self.startup_enabled = not self.startup_enabled
            self.logger.error("切换开机启动失败: %s", message)
            return
        self.logger.info(message)

    def is_startup_enabled(self) -> bool:
        return self.startup_enabled

    def open_logs(self) -> None:
        os.startfile(str(self.base_dir / "logs"))

    def show_window(self) -> None:
        if self.window:
            self.window.show()

    def stop(self) -> None:
        self.logger.info("收到退出请求")
        self.stop_event.set()
        if self.window:
            self.window.stop()


def main() -> int:
    parser = argparse.ArgumentParser(description="WiFi Route Manager")
    parser.add_argument("--once", action="store_true", help="执行一次检测")
    parser.add_argument("--tray", action="store_true", help="托盘模式")
    parser.add_argument("--debug", action="store_true", help="前台调试模式")
    parser.add_argument("--dry-run", action="store_true", help="命中删除条件时只记录，不实际删除")
    parser.add_argument("--sample-route-file", help="使用样本路由文件进行测试，不读取系统路由")
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent.parent
    config = load_config(base_dir / "config.json")
    sample_route_file = Path(args.sample_route_file).resolve() if args.sample_route_file else None

    if args.once:
        app = WifiRouteManagerApp(base_dir, config, sample_route_file=sample_route_file, dry_run=args.dry_run)
        app.check_once()
        return 0

    if args.tray:
        window = StatusWindow()
        app = WifiRouteManagerApp(base_dir, config, sample_route_file=sample_route_file, dry_run=args.dry_run, window=window)
        app.tray_icon = start_tray(app.show_window, app.check_once, app.toggle_startup, app.is_startup_enabled, app.open_logs, app.stop)
        if app.tray_icon is None:
            app.logger.warning("托盘依赖缺失，回退为前台监控模式")
            app.monitor_loop()
            return 0

        thread = threading.Thread(target=app.monitor_loop, daemon=True)
        thread.start()
        window.run()
        return 0

    app = WifiRouteManagerApp(base_dir, config, sample_route_file=sample_route_file, dry_run=args.dry_run)
    app.monitor_loop()
    return 0
