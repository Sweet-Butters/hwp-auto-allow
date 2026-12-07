"""Command line interface for watching prompts and managing setup."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from .watcher import hwp_pids, watch

REGISTRY_KEY = r"Software\HNC\HwpAutomation\Modules"
DEFAULT_MODULE = "FilePathCheckerModule"
STARTUP_FILE = "hwp-auto-allow.vbs"


def _winreg():
    import winreg

    return winreg


def _startup_path():
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise OSError("APPDATA is not set")
    return (
        Path(appdata)
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
        / STARTUP_FILE
    )


def _module_value(name):
    winreg = _winreg()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
            value, kind = winreg.QueryValueEx(key, name)
            return value if kind == winreg.REG_SZ else None
    except FileNotFoundError:
        return None


def _register_module(path, name):
    winreg = _winreg()
    dll = Path(path).expanduser().resolve(strict=True)
    if not dll.is_file():
        raise ValueError("DLL path is not a file")

    with winreg.CreateKeyEx(
        winreg.HKEY_CURRENT_USER,
        REGISTRY_KEY,
        0,
        winreg.KEY_SET_VALUE,
    ) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_SZ, str(dll))
    print(f"Registered {name}: {dll}")


def _unregister_module(name):
    winreg = _winreg()
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            REGISTRY_KEY,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.DeleteValue(key, name)
        print(f"Unregistered {name}")
    except FileNotFoundError:
        print(f"Not registered: {name}")


def _startup_install(only):
    interpreter = Path(sys.executable)
    if interpreter.name.lower() in ("python.exe", "pythonw.exe"):
        interpreter = interpreter.with_name("pythonw.exe")
    if not interpreter.is_file():
        raise FileNotFoundError(f"pythonw.exe not found: {interpreter}")

    args = [str(interpreter), "-m", "hwp_auto_allow", "watch"]
    for directory in only or ():
        args.extend(
            ("--only", str(Path(directory).expanduser().resolve()))
        )

    command = subprocess.list2cmdline(args)
    vbs = (
        'CreateObject("WScript.Shell").Run "'
        + command.replace('"', '""')
        + '", 0, False\n'
    )
    destination = _startup_path()
    destination.write_text(vbs, encoding="utf-16")  # WSH reads UTF-16 (with BOM), not UTF-8
    print(f"Startup installed: {destination}")


def _startup_uninstall():
    destination = _startup_path()
    destination.unlink(missing_ok=True)
    print(f"Startup removed: {destination}")


def _status():
    value = _module_value(DEFAULT_MODULE)
    print(f"Module ({DEFAULT_MODULE}): {value or 'not registered'}")

    startup = _startup_path()
    print(f"Startup: {startup if startup.is_file() else 'not installed'}")

    pids = hwp_pids()
    running = ", ".join(map(str, sorted(pids))) if pids else "not running"
    print(f"Hwp.exe: {running}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hwp-auto-allow")
    commands = parser.add_subparsers(dest="command", required=True)

    watching = commands.add_parser("watch", help="Watch HWP security prompts")
    watching.add_argument("--only", action="append", metavar="DIR")
    watching.add_argument(
        "--button", choices=("allow", "allow-all"), default="allow"
    )
    watching.add_argument("--interval", type=float, default=1.0)
    watching.add_argument("--quiet", action="store_true")

    registering = commands.add_parser(
        "register-module", help="Register a Hancom security DLL"
    )
    registering.add_argument("path_to_dll")
    registering.add_argument("--name", default=DEFAULT_MODULE)

    unregistering = commands.add_parser(
        "unregister-module", help="Remove a module registry value"
    )
    unregistering.add_argument("--name", default=DEFAULT_MODULE)

    startup = commands.add_parser("startup", help="Manage login startup")
    startup.add_argument("action", choices=("install", "uninstall"))
    startup.add_argument("--only", action="append", metavar="DIR")

    commands.add_parser("status", help="Show registration and HWP state")
    args = parser.parse_args(argv)

    if os.name != "nt":
        parser.error("Windows is required")

    try:
        if args.command == "watch":
            watch(
                only=args.only,
                button=args.button,
                interval=args.interval,
                quiet=args.quiet,
            )
        elif args.command == "register-module":
            _register_module(args.path_to_dll, args.name)
        elif args.command == "unregister-module":
            _unregister_module(args.name)
        elif args.command == "startup":
            if args.action == "install":
                _startup_install(args.only)
            else:
                _startup_uninstall()
        else:
            _status()
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as exc:
        parser.exit(1, f"hwp-auto-allow: {exc}\n")
    return 0
