"""Check the native window of a private Windows test process."""

import ctypes
import os
import subprocess
import time
from ctypes import wintypes
from pathlib import Path
from tempfile import TemporaryDirectory

user32 = ctypes.WinDLL("user32", use_last_error=True)
callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.GetWindowThreadProcessId.argtypes = [
    wintypes.HWND,
    ctypes.POINTER(wintypes.DWORD),
]
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.PostMessageW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
exe = Path("dist/KernSight/KernSightDesktop.exe").resolve()
startup = subprocess.STARTUPINFO()
startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
startup.wShowWindow = subprocess.SW_HIDE
with TemporaryDirectory() as tmp:
    started = time.monotonic()
    proc = subprocess.Popen(
        [str(exe)], env=dict(os.environ, KERNSIGHT_HOME=tmp), startupinfo=startup
    )
    found = []

    @callback
    def inspect(hwnd, _):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == proc.pid:
            title = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, title, 256)
            if "Offline review" in title.value:
                found.append(hwnd)
        return True

    try:
        while not found and proc.poll() is None and time.monotonic() - started < 60:
            user32.EnumWindows(inspect, 0)
            time.sleep(0.1)
        if not found:
            raise RuntimeError(f"Expected desktop window not found, exit={proc.poll()}")
        print("Native window opened in", round(time.monotonic() - started, 3), "s")
        user32.PostMessageW(found[0], 0x0010, 0, 0)
        assert proc.wait(timeout=15) == 0
        assert (Path(tmp) / "data/kernsight.sqlite3").is_file()
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
