"""Watch HWP windows and invoke an approved prompt button."""

import os
import threading
import time
from datetime import datetime
from typing import Iterable, Optional

from .core import extract_path, is_within_only

_BUTTONS = {
    "allow": "접근 허용",
    "allow-all": "모두 허용",
}


def hwp_pids():
    """Find Hwp.exe PIDs from a Toolhelp process snapshot.

    Done in-process on purpose: spawning tasklist every poll flashed a
    console window once a second when the watcher ran under pythonw.
    """
    import ctypes
    from ctypes import wintypes

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_void_p),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_wchar * 260),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    kernel32.Process32FirstW.argtypes = (wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W))
    kernel32.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W))
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)

    snapshot = kernel32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if snapshot in (None, wintypes.HANDLE(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    pids = set()
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snapshot, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.casefold() == "hwp.exe":
                pids.add(entry.th32ProcessID)
            ok = kernel32.Process32NextW(snapshot, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snapshot)
    return pids


_HOTKEYS = {
    "allow": "%y",
    "allow-all": "%n",
}


def _closed(window, timeout: float = 1.0) -> bool:
    import win32gui

    handle = window.handle
    deadline = time.monotonic() + timeout
    while True:
        if not win32gui.IsWindow(handle) or not win32gui.IsWindowVisible(handle):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)


def _approve(window, button: str) -> bool:
    """Press the button; return True once the prompt has closed.

    UIA Invoke is tried first, but Hancom's WPF prompt often ignores it
    (the call succeeds and nothing happens), so fall back to the
    button's keyboard accelerator (Alt+Y / Alt+N) on the focused prompt.
    """
    for control in window.descendants(control_type="Button"):
        if control.window_text().strip().startswith(_BUTTONS[button]):
            try:
                control.invoke()
            except Exception:
                pass
            break
    if _closed(window, 0.5):
        return True
    try:
        window.set_focus()
        window.type_keys(_HOTKEYS[button], set_foreground=False)
    except Exception:
        return False
    return _closed(window, 1.5)


def _log(message: str, quiet: bool):
    if not quiet:
        print(
            f"{datetime.now().astimezone().isoformat(timespec='seconds')} "
            f"{message}",
            flush=True,
        )


def watch(
    only: Optional[Iterable[str]] = None,
    button: str = "allow",
    interval: float = 1.0,
    quiet: bool = False,
    stop_event: Optional[threading.Event] = None,
):
    """Poll HWP prompts until stopped."""
    if os.name != "nt":
        raise OSError("hwp-auto-allow requires Windows")
    if button not in _BUTTONS:
        raise ValueError("button must be 'allow' or 'allow-all'")
    if interval <= 0:
        raise ValueError("interval must be positive")

    from pywinauto import Desktop
    import pythoncom

    allowed = (
        None
        if only is None
        else tuple(os.path.abspath(os.fspath(path)) for path in only)
    )
    stop = stop_event if stop_event is not None else threading.Event()
    denied_seen = set()

    pythoncom.CoInitializeEx(0)
    try:
        while not stop.is_set():
            current_denied = set()
            try:
                pids = hwp_pids()
                if pids:
                    for window in Desktop(backend="uia").windows():
                        try:
                            pid = window.process_id()
                            if pid not in pids:
                                continue

                            prompt = window.window_text()
                            if "접근하려는 시도" not in prompt:
                                continue

                            path = extract_path(prompt)
                            if not is_within_only(path, allowed):
                                key = (pid, window.handle, prompt)
                                current_denied.add(key)
                                if key not in denied_seen:
                                    _log(
                                        "skipped outside --only: "
                                        f"{path or '(path not found)'}",
                                        quiet,
                                    )
                                continue

                            if _approve(window, button):
                                _log(
                                    f"clicked {button}: "
                                    f"{path or '(path not found)'}",
                                    quiet,
                                )
                            else:
                                _log(
                                    f"prompt did not close: "
                                    f"{path or '(path not found)'}",
                                    quiet,
                                )
                        except Exception as exc:
                            _log(f"window error: {exc}", quiet)
            except Exception as exc:
                _log(f"watch error: {exc}", quiet)

            denied_seen = current_denied
            stop.wait(interval)
    finally:
        pythoncom.CoUninitialize()


class BackgroundWatcher:
    """A daemon watcher with an explicit stop method."""

    def __init__(self, only=None, button="allow", interval=1.0, quiet=False):
        self._stop_event = threading.Event()
        self._thread = threading.Thread(
            target=watch,
            kwargs={
                "only": only,
                "button": button,
                "interval": interval,
                "quiet": quiet,
                "stop_event": self._stop_event,
            },
            daemon=True,
            name="hwp-auto-allow",
        )
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        self._thread.join()


def start_background(only=None, button="allow", interval=1.0, quiet=False):
    """Start a daemon watcher; call the returned object's stop() to end it."""
    return BackgroundWatcher(
        only=only, button=button, interval=interval, quiet=quiet
    )
