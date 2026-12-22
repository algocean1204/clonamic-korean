"""사용자가 정한 말. '구조로 쓰고 모양으로 쓰지 말라'처럼 고쳐 준 말을 적어 두고 다음 글부터 지킨다.

한 줄에 하나씩 '쓸 말<탭>쓰지 않을 말(쉼표로 여럿)<탭>메모'로 적는다. 사람이 직접 열어 고쳐도 된다.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from . import text as T
from .marks import Mark

PERSONAL, PROJECT = "내 말", "이 프로젝트"
_FILE = "words.tsv"
_PROJECT_FILE = Path(".clonamic") / "korean" / _FILE
_HEADER = "# 쓸 말\t쓰지 않을 말\t메모\n"
_MENTION = re.compile(r"'[^'\n]*'|‘[^’\n]*’")


@dataclass(frozen=True)
class Word:
    use: str
    avoid: tuple[str, ...]
    note: str
    scope: str

    def sentence(self) -> str:
        """모델에게 알려 줄 한 문장."""
        rule = f"{T.quoted(self.use, '으로/로')} 쓴다."
        if self.avoid:
            *others, last = self.avoid
            listed = "".join(f"'{word}', " for word in others) + T.quoted(last, "으로/로")
            rule += f" {listed} 쓰지 않는다."
        return f"{rule} ({self.note})" if self.note else rule


def home() -> Path:
    """개인 설정을 두는 폴더."""
    return Path(os.environ.get("CLONAMIC_KOREAN_HOME") or Path.home() / ".clonamic" / "korean")


def project_file(start: Path) -> Path | None:
    """지금 폴더에서 위로 올라가며 찾은 프로젝트의 단어 파일. 없으면 None."""
    for folder in (start, *start.parents):
        if (folder / _PROJECT_FILE).is_file() and folder != Path.home():
            return folder / _PROJECT_FILE
    return None


def load(start: Path) -> list[Word]:
    """프로젝트에서 정한 말을 앞에 둔다. 둘이 다르면 프로젝트의 것을 따른다."""
    project = project_file(start)
    found = _parse(project, PROJECT) if project else []
    decided = {word.use for word in found}
    return found + [word for word in _parse(home() / _FILE, PERSONAL) if word.use not in decided]


def add(use: str, avoid: list[str], note: str, *, project: Path | None) -> Path:
    """단어를 적는다. 같은 '쓸 말'이 있으면 쓰지 않을 말을 합치고 메모를 새것으로 바꾼다."""
    path = project / _PROJECT_FILE if project else home() / _FILE
    kept, merged = [], list(avoid)
    for word in _parse(path, ""):
        if word.use == use:
            merged = [*word.avoid, *(new for new in avoid if new not in word.avoid)]
            note = note or word.note
        else:
            kept.append(word)
    _write(path, [*kept, Word(use, tuple(merged), note, "")])
    return path


def remove(name: str, start: Path) -> list[Path]:
    """'쓸 말'이나 '쓰지 않을 말'이 name인 줄을 지우고, 고친 파일을 돌려준다."""
    changed = []
    for path in filter(None, (project_file(start), home() / _FILE)):
        words = _parse(path, "")
        kept = [word for word in words if name != word.use and name not in word.avoid]
        if len(kept) != len(words):
            _write(path, kept)
            changed.append(path)
    return changed


def broken(text: str, words: list[Word]) -> list[Mark]:
    """글에 남아 있는 '쓰지 않을 말'."""
    body = _MENTION.sub(lambda found: " " * len(found.group()), T.mask_quotes(T.mask(text)))
    return sorted(
        Mark(hit.start(), hit.end(), "정한 말", word.sentence())
        for word in words
        for avoided in word.avoid
        for hit in re.finditer(_pattern(avoided), body)
    )


def _pattern(word: str) -> str:
    spaced = r"\s+".join(map(re.escape, word.split()))
    return rf"(?<![A-Za-z]){spaced}(?![A-Za-z])" if word.isascii() else rf"(?<![가-힣]){spaced}"


def _parse(path: Path, scope: str) -> list[Word]:
    if not path.is_file():
        return []
    words = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        use, avoid, note = (cell.strip() for cell in (line + "\t\t").split("\t")[:3])
        if use:
            words.append(Word(use, tuple(filter(None, map(str.strip, avoid.split(",")))), note, scope))
    return words


def _write(path: Path, words: list[Word]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = (f"{word.use}\t{', '.join(word.avoid)}\t{word.note}\n" for word in words)
    path.write_text(_HEADER + "".join(rows), encoding="utf-8")
