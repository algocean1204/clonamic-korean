"""두 글에서 달라진 곳을 단위(어절)로 찾아 앞뒤와 함께 보여 준다. 교정한 글을 확인할 때 쓴다."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from . import text as T

_AROUND = 2
_LONG_CHANGE = 60


def changes(source: str, result: str) -> list[str]:
    """'원문 → 고친 글' 한 줄씩. 바뀌지 않은 곳은 앞뒤 두 어절만 붙인다."""
    old, new = _words(source), _words(result)
    lines = []
    for kind, a, b, c, d in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        before = " ".join(old[max(0, a - _AROUND) : a])
        after = " ".join(old[b : b + _AROUND])
        removed, added = T.one_line(" ".join(old[a:b]), _LONG_CHANGE), T.one_line(" ".join(new[c:d]), _LONG_CHANGE)
        lines.append(f"{before} [{removed or '없음'} → {added or '뺌'}] {after}".strip())
    return lines


def changed_share(source: str, result: str) -> float:
    """원문의 어절 가운데 바뀐 비율(0~1)."""
    old, new = _words(source), _words(result)
    kept = sum(block.size for block in SequenceMatcher(None, old, new, autojunk=False).get_matching_blocks())
    return 1 - kept / max(1, len(old))


def _words(text: str) -> list[str]:
    return re.findall(r"\S+", text)
