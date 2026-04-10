from __future__ import annotations

import logging
import queue
import tkinter as tk
from tkinter.scrolledtext import ScrolledText


class TkTextHandler(logging.Handler):
    def __init__(self, window: "StatusWindow") -> None:
        super().__init__()
        self.window = window

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
        except Exception:
            message = record.getMessage()
        self.window.append_log(message)


class StatusWindow:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("WiFi Manager")
        self.root.geometry("900x520")
        self.root.configure(bg="black")
        self.root.protocol("WM_DELETE_WINDOW", self.hide)

        self.status_var = tk.StringVar(value="正在启动...")
        status = tk.Label(
            self.root,
            textvariable=self.status_var,
            bg="black",
            fg="#00ff66",
            font=("Consolas", 12, "bold"),
            anchor="w",
            padx=12,
            pady=10,
        )
        status.pack(fill="x")

        self.log_view = ScrolledText(
            self.root,
            bg="black",
            fg="#00ff66",
            insertbackground="#00ff66",
            insertwidth=0,
            font=("Consolas", 10),
            relief="flat",
            borderwidth=0,
            takefocus=0,
        )
        self.log_view.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.log_view.configure(state="disabled")

        self._queue: queue.Queue[str] = queue.Queue()
        self._closed = False
        self.root.after(250, self._flush_logs)

    def set_status(self, text: str) -> None:
        self.root.after(0, lambda: self.status_var.set(text))

    def append_log(self, message: str) -> None:
        self._queue.put(message)

    def _flush_logs(self) -> None:
        messages: list[str] = []
        while not self._queue.empty():
            messages.append(self._queue.get_nowait())
        if messages:
            self.log_view.configure(state="normal")
            self.log_view.insert("end", "\n".join(messages) + "\n")
            self.log_view.see("end")
            self.log_view.configure(state="disabled")
        if not self._closed:
            self.root.after(250, self._flush_logs)

    def show(self) -> None:
        self.root.after(0, self._show_now)

    def _show_now(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide(self) -> None:
        self.root.after(0, self.root.withdraw)

    def run(self) -> None:
        self.root.mainloop()

    def stop(self) -> None:
        self._closed = True
        self.root.after(0, self.root.destroy)
