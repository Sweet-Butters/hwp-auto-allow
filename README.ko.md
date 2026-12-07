# hwp-auto-allow

[English](README.md)

한컴오피스 한글(HWP) COM 자동화 중 다음 보안 팝업을 처리하는 작은 비공식 Windows 도구입니다.

> 한글을 이용하여 위 파일에 접근하려는 시도(파일의 손상 또는 유출의 위험 등)가 있습니다. ... [접근 허용(Y)] [모두 허용(N)] [허용 안 함(A)] [모두 안 함(C)]

Windows, Python 3.9 이상, 한글이 필요합니다. 기본값은 **접근 허용** 버튼입니다. 한컴 DLL은 배포하지 않습니다.

## 설치

```powershell
pip install git+https://github.com/Sweet-Butters/hwp-auto-allow
```

## 사용

작업 폴더의 팝업만 처리합니다. 폴더가 여러 개면 `--only`를 반복합니다.

```powershell
hwp-auto-allow watch --only "C:\work\hwp"
```

파이썬 COM 자동화 스크립트에서 파일을 열기 전에 데몬 감시 스레드를 시작합니다. 반환 객체를 보관하고 작업 후 `stop()`을 호출합니다.

```python
from hwp_auto_allow import start_background

watcher = start_background(only=[r"C:\work\hwp"])
# 이 위치에서 한글 COM 자동화를 실행합니다.
watcher.stop()
```

로그인할 때 콘솔 창 없이 실행합니다.

```powershell
hwp-auto-allow startup install --only "C:\work\hwp"
hwp-auto-allow startup uninstall
```

`watch`에는 `--button allow|allow-all`, `--interval 1.0`, `--quiet` 옵션이 있습니다. 클릭마다 시각과 경로를 기록하고, `--only` 밖의 팝업은 누르지 않고 기록합니다. 전경 감시는 Ctrl+C로 종료합니다. `hwp-auto-allow status`는 모듈 등록, 시작프로그램 파일, 실행 중인 Hwp.exe PID를 표시합니다.

## 공식 보안승인모듈

호환되는 한컴 FilePathCheckerModule DLL이 있다면 공식 방식을 사용할 수 있습니다. DLL 전체 경로를 `HKCU\Software\HNC\HwpAutomation\Modules`에 등록하고 자동화 코드에서 `hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")`을 호출합니다. 아래 명령은 해당 레지스트리 값을 등록하거나 제거합니다.

```powershell
hwp-auto-allow register-module "C:\path\to\FilePathCheckerModule.dll"
hwp-auto-allow unregister-module
```

확인한 한컴오피스 2024 설치본에는 DLL이 없었습니다. 한컴 또는 적법한 배포처에서 구하세요. 이 저장소에는 포함하지 않습니다.

## 보안 주의

이 팝업은 악성 매크로·스크립트의 파일 접근을 막는 장치입니다. `--only`로 작업 폴더를 제한하는 것을 권장합니다. 제한 없이 허용하는 기능은 본인 PC에서 본인 자동화만 실행할 때만 사용하세요. `allow-all`은 기본 버튼보다 허용 범위가 넓습니다.

한컴과 무관한 비공식 도구입니다.
