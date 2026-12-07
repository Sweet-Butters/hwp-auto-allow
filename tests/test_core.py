from hwp_auto_allow.core import extract_path, is_within_only


def test_extract_drive_path():
    text = (
        "접근하려는 시도\n"
        "C:\\Work Files\\report.hwp\n"
        "접근 허용 : ALT+Y"
    )
    assert extract_path(text) == r"C:\Work Files\report.hwp"


def test_extract_missing_path():
    assert extract_path("접근하려는 시도") is None


def test_only_normalizes_case_and_dot_segments():
    assert is_within_only(
        r"c:\WORK\draft\..\report.hwp", [r"C:\work"]
    )


def test_only_rejects_sibling_prefix():
    assert not is_within_only(
        r"C:\workspace\secret.hwp", [r"C:\work"]
    )


def test_only_rejects_missing_or_other_drive():
    assert not is_within_only(None, [r"C:\work"])
    assert not is_within_only(
        r"D:\work\file.hwp", [r"C:\work"]
    )


def test_unrestricted_allows_missing_path():
    assert is_within_only(None, None)


def test_forward_slash_path():
    # Hancom shows the path exactly as the automation client passed it,
    # so scripts that use forward slashes produce prompts like this.
    prompt = (
        "\uf53a글\r\nC:/Users/user/work/t1.hwp\n"
        "\uf53a글을 이용하여 위 파일에 접근하려는 시도가 있습니다.\r\n"
    )
    path = extract_path(prompt)
    assert path == "C:/Users/user/work/t1.hwp"
    assert is_within_only(path, [r"C:\Users\user\work"])
    assert not is_within_only(path, [r"C:\Users\user\other"])


def test_real_prompt_text():
    prompt = (
        "\uf53a글\r\n" r"C:\Users\user\work\form_copy.hwp" "\n"
        "\uf53a글을 이용하여 위 파일에 접근하려는 시도(파일의 손상 또는 유출의 위험 등)가 있습니다.\n"
        "정상적인 작업 과정에만 접근을 허용하십시오.\r\n"
        "접근 허용Y 모두 허용N 허용 안 함A 모두 안 함C \r\n"
    )
    path = extract_path(prompt)
    assert path == r"C:\Users\user\work\form_copy.hwp"
    assert is_within_only(path, [r"C:\Users\USER\Work"])
    assert not is_within_only(path, [r"C:\Users\other"])
