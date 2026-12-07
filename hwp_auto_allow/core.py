"""Path handling independent of Windows UI and COM."""

import ntpath
import re
from typing import Iterable, Optional

_PATH = re.compile(
    r'(?<![A-Za-z0-9])(?:[A-Za-z]:[\\/]|\\\\[^\\\s]+\\[^\\\s]+\\)[^\r\n<>|"?*]+'
)


def extract_path(text: str) -> Optional[str]:
    """Return the first Windows absolute path in a prompt."""
    match = _PATH.search(text)
    if not match:
        return None
    return match.group(0).strip().rstrip(".,;:)]}。") or None


def is_within_only(
    path: Optional[str], directories: Optional[Iterable[str]]
) -> bool:
    """Check whether a path is within an allowed directory."""
    if directories is None:
        return True
    if not path or not ntpath.isabs(path):
        return False

    candidate = ntpath.normcase(ntpath.normpath(path))
    for directory in directories:
        if not directory:
            continue
        root = ntpath.normcase(ntpath.normpath(directory))
        if not ntpath.isabs(root):
            continue
        try:
            if ntpath.commonpath((candidate, root)) == root:
                return True
        except ValueError:
            pass
    return False
