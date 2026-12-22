"""분량을 센다. 글자 수 제한이 있는 글과 말로 읽을 글에 쓴다."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from . import text as T

SPOKEN_PER_MINUTE = 300
_MANUSCRIPT_SHEET = 200
_MARKUP = re.compile(r"(?m)^#{1,6} |\*\*|^\s*[-*•] ")


@dataclass(frozen=True)
class Size:
    with_spaces: int
    without_spaces: int
    line_breaks: int
    bytes_two: int
    sentences: int
    paragraphs: int
    has_markup: bool

    @property
    def sheets(self) -> int:
        return math.ceil(self.with_spaces / _MANUSCRIPT_SHEET)

    @property
    def spoken_seconds(self) -> int:
        return round(60 * self.without_spaces / SPOKEN_PER_MINUTE)


def measure(text: str) -> Size:
    body = text.strip()
    one_piece = body.replace("\n", "")
    return Size(
        with_spaces=len(one_piece),
        without_spaces=len(re.sub(r"\s", "", body)),
        line_breaks=body.count("\n"),
        bytes_two=sum(1 if ord(letter) < 128 else 2 for letter in one_piece),
        sentences=len(T.sentences(T.mask(text))),
        paragraphs=len(re.findall(r"(?s)\S.*?(?=\n[ \t]*\n|\Z)", body)),
        has_markup=bool(_MARKUP.search(body)),
    )


def report(size: Size, limit: int | None = None, unit: str = "공백 포함") -> list[str]:
    minutes, seconds = divmod(size.spoken_seconds, 60)
    lines = [
        f"공백 포함 {size.with_spaces:,}자, 공백 제외 {size.without_spaces:,}자 (줄바꿈 {size.line_breaks}번은 세지 않았다)",
        f"한글을 2바이트로 세면 {size.bytes_two:,}바이트, 200자 원고지로 약 {size.sheets}장",
        f"문장 {size.sentences}개, 문단 {size.paragraphs}개",
        f"말로 읽으면 약 {minutes}분 {seconds}초 (공백을 빼고 1분에 {SPOKEN_PER_MINUTE}자)",
    ]
    if size.has_markup:
        lines.append("제목, 굵은 글씨, 목록 기호까지 센 값이다. 붙여 넣을 곳에서 기호가 빠지면 조금 줄어든다")
    if limit is not None:
        used = {"공백 포함": size.with_spaces, "공백 제외": size.without_spaces, "바이트": size.bytes_two}[unit]
        name = "바이트" if unit == "바이트" else "자"
        left = limit - used
        state = f"{left:,}{name} 남았다" if left >= 0 else f"{-left:,}{name} 넘쳤다. 줄여야 한다"
        lines.append(f"{unit} {limit:,}{name} 제한: {used:,}{name}라서 {state}")
    return lines
