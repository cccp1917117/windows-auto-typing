"""Windows 可视化模拟打字工具。"""

from __future__ import annotations

import ctypes
import queue
import random
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


if sys.platform != "win32":
    raise SystemExit("此程序仅支持 Windows。")


user32 = ctypes.WinDLL("user32", use_last_error=True)
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_Q = 0x51
VK_CONTROL = 0x11
VK_MENU = 0x12


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_ulong),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", ctypes.c_ulong), ("u", INPUT_UNION)]


user32.SendInput.argtypes = (ctypes.c_uint, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = ctypes.c_uint
user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
user32.GetAsyncKeyState.restype = ctypes.c_short


def key_is_down(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


def emergency_stop_pressed() -> bool:
    return (
        key_is_down(VK_CONTROL)
        and key_is_down(VK_MENU)
        and key_is_down(VK_Q)
    )


def send_utf16_unit(unit: int) -> None:
    events = (INPUT * 2)(
        INPUT(
            type=INPUT_KEYBOARD,
            ki=KEYBDINPUT(0, unit, KEYEVENTF_UNICODE, 0, 0),
        ),
        INPUT(
            type=INPUT_KEYBOARD,
            ki=KEYBDINPUT(
                0,
                unit,
                KEYEVENTF_UNICODE | KEYEVENTF_KEYUP,
                0,
                0,
            ),
        ),
    )
    sent = user32.SendInput(2, events, ctypes.sizeof(INPUT))
    if sent != 2:
        raise ctypes.WinError(ctypes.get_last_error())


def send_character(character: str) -> None:
    encoded = character.encode("utf-16-le", errors="surrogatepass")
    for offset in range(0, len(encoded), 2):
        send_utf16_unit(int.from_bytes(encoded[offset : offset + 2], "little"))


def interruptible_wait(seconds: float, stop_event: threading.Event) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if stop_event.wait(min(0.03, max(0.0, end - time.monotonic()))):
            return False
        if emergency_stop_pressed():
            stop_event.set()
            return False
    return True


class TypingApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("模拟人工打字工具")
        self.root.geometry("820x650")
        self.root.minsize(680, 540)

        self.stop_event = threading.Event()
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.worker: threading.Thread | None = None

        self.char_min = tk.StringVar(value="0.04")
        self.char_max = tk.StringVar(value="0.20")
        self.word_min = tk.StringVar(value="0.30")
        self.word_max = tk.StringVar(value="5.00")
        self.countdown = tk.StringVar(value="5")
        self.status = tk.StringVar(value="就绪")

        self._build_ui()
        self.root.after(80, self._process_events)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        ttk.Label(
            outer,
            text="模拟人工打字工具",
            font=("Microsoft YaHei UI", 18, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            outer,
            text="输入或载入内容，点击开始后切换到 Word、网页或其他输入位置。",
        ).pack(anchor="w", pady=(4, 12))

        text_bar = ttk.Frame(outer)
        text_bar.pack(fill="x")
        ttk.Label(text_bar, text="需要输入的内容").pack(side="left")
        ttk.Button(text_bar, text="打开文本文件", command=self._open_file).pack(
            side="right"
        )
        ttk.Button(text_bar, text="清空", command=self._clear_text).pack(
            side="right", padx=(0, 8)
        )

        text_frame = ttk.Frame(outer)
        text_frame.pack(fill="both", expand=True, pady=(6, 14))
        self.text_box = tk.Text(
            text_frame,
            wrap="word",
            undo=True,
            font=("Segoe UI", 11),
            padx=10,
            pady=10,
        )
        scrollbar = ttk.Scrollbar(
            text_frame, orient="vertical", command=self.text_box.yview
        )
        self.text_box.configure(yscrollcommand=scrollbar.set)
        self.text_box.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        settings = ttk.LabelFrame(outer, text="速度设置（秒）", padding=12)
        settings.pack(fill="x")
        entries = [
            ("字符最短", self.char_min),
            ("字符最长", self.char_max),
            ("单词最短", self.word_min),
            ("单词最长", self.word_max),
            ("开始倒计时", self.countdown),
        ]
        for column, (label, variable) in enumerate(entries):
            group = ttk.Frame(settings)
            group.grid(row=0, column=column, sticky="ew", padx=5)
            settings.columnconfigure(column, weight=1)
            ttk.Label(group, text=label).pack(anchor="w")
            ttk.Entry(group, textvariable=variable, width=10).pack(
                fill="x", pady=(4, 0)
            )

        ttk.Label(
            outer,
            text="默认：字符间隔 0.04–0.20 秒，单词间隔 0.30–5.00 秒。"
            "  随时按 Ctrl+Alt+Q 紧急停止。",
        ).pack(anchor="w", pady=(10, 12))

        controls = ttk.Frame(outer)
        controls.pack(fill="x")
        self.start_button = ttk.Button(
            controls, text="开始输入", command=self._start
        )
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(
            controls, text="停止", command=self._stop, state="disabled"
        )
        self.stop_button.pack(side="left", padx=8)
        ttk.Label(controls, textvariable=self.status).pack(side="right")

    def _open_file(self) -> None:
        path = filedialog.askopenfilename(
            title="选择 UTF-8 文本文件",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8-sig") as file:
                content = file.read()
        except (OSError, UnicodeError) as exc:
            messagebox.showerror("无法打开文件", str(exc))
            return
        self.text_box.delete("1.0", "end")
        self.text_box.insert("1.0", content)
        self.status.set(f"已载入 {len(content)} 个字符")

    def _clear_text(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        self.text_box.delete("1.0", "end")
        self.status.set("就绪")

    def _read_settings(self) -> tuple[float, float, float, float, int]:
        try:
            values = (
                float(self.char_min.get()),
                float(self.char_max.get()),
                float(self.word_min.get()),
                float(self.word_max.get()),
                int(self.countdown.get()),
            )
        except ValueError as exc:
            raise ValueError("所有速度必须是数字，倒计时必须是整数。") from exc

        char_min, char_max, word_min, word_max, countdown = values
        if not 0 <= char_min <= char_max:
            raise ValueError("字符间隔必须满足：0 ≤ 最短 ≤ 最长。")
        if not 0 <= word_min <= word_max:
            raise ValueError("单词间隔必须满足：0 ≤ 最短 ≤ 最长。")
        if countdown < 0:
            raise ValueError("倒计时不能小于 0。")
        return values

    def _start(self) -> None:
        text = self.text_box.get("1.0", "end-1c")
        if not text:
            messagebox.showwarning("没有内容", "请先输入或载入需要打字的内容。")
            return
        try:
            settings = self._read_settings()
        except ValueError as exc:
            messagebox.showerror("设置有误", str(exc))
            return

        self.stop_event.clear()
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.text_box.configure(state="disabled")
        self.worker = threading.Thread(
            target=self._typing_worker,
            args=(text, *settings),
            daemon=True,
        )
        self.worker.start()

    def _stop(self) -> None:
        self.stop_event.set()
        self.status.set("正在停止…")

    def _typing_worker(
        self,
        text: str,
        char_min: float,
        char_max: float,
        word_min: float,
        word_max: float,
        countdown: int,
    ) -> None:
        typed = 0
        try:
            for remaining in range(countdown, 0, -1):
                self.events.put(("status", f"{remaining} 秒后开始，请点击目标位置…"))
                if not interruptible_wait(1.0, self.stop_event):
                    self.events.put(("finished", ("已停止", typed)))
                    return

            self.events.put(("status", "正在输入…按 Ctrl+Alt+Q 可停止"))
            total = len(text.replace("\r", ""))
            for character in text:
                if self.stop_event.is_set() or emergency_stop_pressed():
                    self.stop_event.set()
                    self.events.put(("finished", ("已停止", typed)))
                    return
                if character == "\r":
                    continue

                send_character("\r" if character == "\n" else character)
                typed += 1
                self.events.put(("progress", (typed, total)))
                delay = (
                    random.uniform(word_min, word_max)
                    if character.isspace()
                    else random.uniform(char_min, char_max)
                )
                if not interruptible_wait(delay, self.stop_event):
                    self.events.put(("finished", ("已停止", typed)))
                    return
            self.events.put(("finished", ("输入完成", typed)))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _process_events(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "status":
                    self.status.set(str(value))
                elif kind == "progress":
                    typed, total = value
                    self.status.set(f"正在输入：{typed}/{total}")
                elif kind == "finished":
                    label, typed = value
                    self.status.set(f"{label}，共输入 {typed} 个字符")
                    self._reset_controls()
                elif kind == "error":
                    self.status.set("输入失败")
                    self._reset_controls()
                    messagebox.showerror("输入失败", str(value))
        except queue.Empty:
            pass
        self.root.after(80, self._process_events)

    def _reset_controls(self) -> None:
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.text_box.configure(state="normal")

    def _on_close(self) -> None:
        self.stop_event.set()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("vista")
    except tk.TclError:
        pass
    if "--check" in sys.argv:
        root.update()
        root.destroy()
        print("Startup check passed.")
        return
    TypingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
