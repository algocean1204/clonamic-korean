"""긴 글을 나누고, 고친 조각을 다시 붙인다.

코드 블록은 '⟦코드 1⟧' 같은 자리표로 바꾸어 두었다가 붙일 때 원래대로 돌려놓는다. 그래서 글을 옮기거나 고치는 동안
코드가 한 글자도 바뀌지 않는다. 붙이기 전에는 조각마다 자리표와 제목의 수가 원문과 같은지 확인한다.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SIZE = 4000
_MANIFEST = "parts.json"
_CODE = re.compile(r"(?ms)^(?P<indent>[ \t]*)(?P<fence>```|~~~)[^\n]*\n.*?^[ \t]*(?P=fence)[ \t]*$")
_PLACE = re.compile(r"⟦코드 (\d+)⟧")
_HEADING = re.compile(r"(?m)^(#{1,6}) ")
_BIG_HEADING = re.compile(r"\A#{1,2} ")


class BrokenParts(Exception):
    """조각이 빠졌거나 원문과 어긋나서 붙일 수 없다. 고칠 곳을 한 줄씩 담는다."""


@dataclass(frozen=True)
class Part:
    source: Path
    result: Path
    text: str

    @property
    def title(self) -> str:
        return self.text.strip().split("\n", 1)[0][:50]


def split(text: str, folder: Path, size: int = DEFAULT_SIZE) -> list[Part]:
    """글을 size자 안팎의 조각으로 나누어 폴더에 저장한다. 문단, 목록, 표의 중간에서는 자르지 않는다."""
    if folder.exists() and any(folder.iterdir()):
        raise BrokenParts(f"{folder}이(가) 비어 있지 않다. 새 폴더 이름을 준다")
    codes: list[str] = []

    def set_aside(found: re.Match[str]) -> str:
        codes.append(found.group()[len(found["indent"]) :])
        return f"{found['indent']}⟦코드 {len(codes)}⟧"

    pieces = _gather(_CODE.sub(set_aside, text), size)
    folder.mkdir(parents=True, exist_ok=True)
    parts = [_part(folder, number, piece) for number, piece in enumerate(pieces, 1)]
    for part in parts:
        part.source.write_text(part.text, encoding="utf-8")
    manifest = {"parts": len(parts), "codes": codes}
    (folder / _MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return parts


def join(folder: Path) -> str:
    """새로 쓴 조각을 차례대로 붙이고 코드를 돌려놓는다. 하나라도 어긋나면 붙이지 않고 BrokenParts를 낸다."""
    try:
        manifest = json.loads((folder / _MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BrokenParts(f"{folder}에서 {_MANIFEST}을 읽지 못했다. split으로 나눈 폴더인지 확인한다") from error
    problems, results = [], []
    for number in range(1, manifest["parts"] + 1):
        part = _part(folder, number, "")
        source = part.source.read_text(encoding="utf-8")
        if not part.result.is_file():
            problems.append(f"{part.result.name}이(가) 없다")
            continue
        result = part.result.read_text(encoding="utf-8").strip("\n") + "\n"
        problems += [f"{part.result.name}: {problem}" for problem in _differences(source, result)]
        results.append(result)
    if problems:
        raise BrokenParts("\n".join(problems))
    codes = manifest["codes"]
    return _PLACE.sub(lambda found: codes[int(found[1]) - 1], "\n".join(results))


def _part(folder: Path, number: int, text: str) -> Part:
    return Part(folder / f"{number:02}.src.md", folder / f"{number:02}.new.md", text)


def _gather(text: str, size: int) -> list[str]:
    """빈 줄로 나뉜 덩어리를 size를 넘지 않게 모은다. 큰 제목이 나오면 절반만 찼어도 새 조각을 시작한다."""
    pieces: list[list[str]] = [[]]
    for block in re.split(r"\n[ \t]*\n+", text.strip("\n")):
        current = pieces[-1]
        length = sum(map(len, current))
        full = length + len(block) > size or (_BIG_HEADING.match(block) and length > size / 2)
        if full and not all(map(_HEADING.match, current)):
            # 제목이 조각의 맨 끝에 홀로 남으면 다음 조각으로 넘긴다.
            pieces.append([current.pop()] if _HEADING.match(current[-1]) else [])
        pieces[-1].append(block)
    return ["\n\n".join(piece) + "\n" for piece in pieces]


def _differences(source: str, result: str) -> list[str]:
    before, after = _PLACE.findall(source), _PLACE.findall(result)
    problems = []
    if before != after:
        lost = [number for number in before if number not in after]
        detail = f"빠진 것: {', '.join(lost)}번" if lost else "차례가 바뀌었거나 겹쳤다"
        problems.append(f"코드 자리표가 원문과 다르다({len(before)}개 → {len(after)}개, {detail})")
    old, new = _HEADING.findall(source), _HEADING.findall(result)
    if old != new:
        problems.append(f"제목의 수나 단계가 원문과 다르다({len(old)}개 → {len(new)}개)")
    return problems
