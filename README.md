# hwp-auto-allow

[한국어](README.ko.md)

A small, unofficial Windows tool for Hancom Office HWP COM automation. It handles the HWP security prompt that says:

> 한글을 이용하여 위 파일에 접근하려는 시도(파일의 손상 또는 유출의 위험 등)가 있습니다. ... [접근 허용(Y)] [모두 허용(N)] [허용 안 함(A)] [모두 안 함(C)]

Requires Windows, Python 3.9+, and Hancom HWP. It clicks **접근 허용** by default. It does not distribute a Hancom DLL.

## Install

```powershell
pip install git+https://github.com/Sweet-Butters/hwp-auto-allow
```

## Use

Watch prompts in a work folder. Repeat `--only` for more folders:

```powershell
hwp-auto-allow watch --only "C:\work\hwp"
```

In a Python COM automation script, start a daemon watcher before opening files. Keep the returned object alive and call `stop()` when finished:

```python
from hwp_auto_allow import start_background

watcher = start_background(only=[r"C:\work\hwp"])
# Your HWP COM automation runs here.
watcher.stop()
```

Run at login without a console window:

```powershell
hwp-auto-allow startup install --only "C:\work\hwp"
hwp-auto-allow startup uninstall
```

`watch` supports `--button allow|allow-all`, `--interval 1.0`, and `--quiet`. It logs each click with time and path; prompts outside `--only` are skipped and logged. Stop a foreground watcher with Ctrl+C. `hwp-auto-allow status` reports the module registry value, startup file, and running Hwp.exe PIDs.

## Official security module

Hancom's FilePathCheckerModule DLL is the official alternative if you have a compatible copy. Register its full path under `HKCU\Software\HNC\HwpAutomation\Modules` and call `hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")` in your automation script. These commands set or remove that registry value:

```powershell
hwp-auto-allow register-module "C:\path\to\FilePathCheckerModule.dll"
hwp-auto-allow unregister-module
```

The DLL was absent from one Hancom Office 2024 installation. Obtain it through Hancom or a licensed distribution; this repository does not include it.

## Security

This prompt helps prevent malicious macros and scripts from accessing files. Use `--only` to limit approval to your work folders. Use unrestricted approval only on your own PC when you run only your own automation. `allow-all` is broader than the default button.

This is an unofficial tool and is not affiliated with Hancom.
