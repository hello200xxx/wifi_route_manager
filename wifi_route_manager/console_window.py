from __future__ import annotations

import ctypes
from ctypes import wintypes


SW_HIDE = 0
SW_SHOW = 5
SW_RESTORE = 9
WM_CLOSE = 0x0010
GWL_WNDPROC = -4

if ctypes.sizeof(ctypes.c_void_p) == 8:
    LONG_PTR = ctypes.c_longlong
else:
    LONG_PTR = ctypes.c_long

WNDPROC = ctypes.WINFUNCTYPE(LONG_PTR, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

GetConsoleWindow = ctypes.windll.kernel32.GetConsoleWindow
ShowWindow = ctypes.windll.user32.ShowWindow
SetForegroundWindow = ctypes.windll.user32.SetForegroundWindow
IsWindowVisible = ctypes.windll.user32.IsWindowVisible
CallWindowProcW = ctypes.windll.user32.CallWindowProcW
SetWindowLongPtrW = ctypes.windll.user32.SetWindowLongPtrW

GetConsoleWindow.restype = wintypes.HWND
ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
SetForegroundWindow.argtypes = [wintypes.HWND]
IsWindowVisible.argtypes = [wintypes.HWND]
IsWindowVisible.restype = wintypes.BOOL
CallWindowProcW.argtypes = [LONG_PTR, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
CallWindowProcW.restype = LONG_PTR
SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LONG_PTR]
SetWindowLongPtrW.restype = LONG_PTR


class ConsoleWindowController:
    def __init__(self) -> None:
        self.hwnd = GetConsoleWindow()
        self._previous_wndproc = None
        self._wndproc = None

    def available(self) -> bool:
        return bool(self.hwnd)

    def hide(self) -> None:
        if self.available():
            ShowWindow(self.hwnd, SW_HIDE)

    def show(self) -> None:
        if self.available():
            ShowWindow(self.hwnd, SW_RESTORE)
            ShowWindow(self.hwnd, SW_SHOW)
            SetForegroundWindow(self.hwnd)

    def is_visible(self) -> bool:
        return bool(self.available() and IsWindowVisible(self.hwnd))

    def install_close_to_tray(self) -> bool:
        if not self.available() or self._wndproc is not None:
            return self.available()

        @WNDPROC
        def wndproc(hwnd, msg, wparam, lparam):
            if msg == WM_CLOSE:
                self.hide()
                return 0
            return CallWindowProcW(self._previous_wndproc, hwnd, msg, wparam, lparam)

        self._wndproc = wndproc
        self._previous_wndproc = SetWindowLongPtrW(self.hwnd, GWL_WNDPROC, LONG_PTR(ctypes.cast(self._wndproc, ctypes.c_void_p).value))
        return True
