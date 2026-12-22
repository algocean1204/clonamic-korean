"""자막 파일(SRT, VTT)을 본다. 줄 길이, 줄 수, 읽는 속도, 줄 끝의 문장 부호, 원문과 달라진 시간을 찾는다."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass

LINE_WIDTH = 16.0  # 한 줄에 들어가는 글자 수
READING_SPEED = 12.0  # 어른이 1초에 읽는 글자 수
_MOST_LINES = 2
_SAME_TIME = 0.05  # 초. 형식을 바꾸다가 생기는 차이는 넘어간다

_CLOCK = r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})"
_TIMING = re.compile(rf"{_CLOCK}\s*-->\s*{_CLOCK}")
_TAG = re.compile(r"<[^>\n]*>|\{[^}\n]*\}")
_CLOSING_MARK = re.compile(r"(?<!\.)[.,]$")  # 말줄임표로 쓴 '...'은 뺀다


class UnreadableSubtitles(Exception):
    """자막 파일로 읽을 수 없다."""


@dataclass(frozen=True)
class Cue:
    number: int
    start: float
    end: float
    lines: tuple[str, ...]

    def __str__(self) -> str:
        minutes, seconds = divmod(int(self.start), 60)
        hours, minutes = divmod(minutes, 60)
        return f"{self.number}번({hours:02}:{minutes:02}:{seconds:02})"

    @property
    def spoken(self) -> str:
        return " / ".join(self.lines)


def parse(text: str) -> list[Cue]:
    cues: list[Cue] = []
    for block in re.split(r"\n[ \t]*\n", text.replace("\r\n", "\n")):
        timing = _TIMING.search(block)
        if timing is None:
            continue  # WEBVTT 머리말과 NOTE처럼 시간이 없는 덩어리
        above = block[: timing.start()].strip()
        below = block[timing.end() :].split("\n")[1:]
        cues.append(
            Cue(
                number=int(above) if above.isdigit() else len(cues) + 1,
                start=_seconds(*timing.groups()[:4]),
                end=_seconds(*timing.groups()[4:]),
                lines=tuple(filter(None, (_TAG.sub("", line).strip() for line in below))),
            )
        )
    if not cues:
        raise UnreadableSubtitles("자막을 찾지 못했다. SRT나 VTT 파일인지 확인한다.")
    return cues


def inspect(cues: list[Cue], line_width: float, speed: float) -> list[str]:
    return [f"{cue} {problem}" for cue in cues for problem in _hard_to_read(cue, line_width, speed)]


def compare(source: list[Cue], result: list[Cue]) -> list[str]:
    if len(source) != len(result):
        return [f"원문은 자막이 {len(source)}개인데 새 파일은 {len(result)}개다. 합치거나 빠뜨린 곳을 찾는다"]
    return [f"{after} {problem}" for before, after in zip(source, result) for problem in _changed(before, after)]


def width(line: str) -> float:
    """한글은 1, 빈칸과 영문자와 문장 부호는 0.5로 센다."""
    return sum(1.0 if unicodedata.east_asian_width(letter) in "WF" else 0.5 for letter in line)


def _hard_to_read(cue: Cue, line_width: float, speed: float) -> Iterator[str]:
    if len(cue.lines) > _MOST_LINES:
        yield f"줄이 {len(cue.lines)}개다. {_MOST_LINES}줄까지 쓴다"
    for line in cue.lines:
        if width(line) > line_width:
            yield f"한 줄이 {width(line):g}자다. {line_width:g}자까지 쓴다: {line}"
        if _CLOSING_MARK.search(line):
            yield f"줄 끝에 마침표나 쉼표가 있다: {line}"
    letters, seconds = sum(map(width, cue.lines)), max(0.0, cue.end - cue.start)
    if letters > speed * seconds:
        yield f"{seconds:.1f}초 동안 {letters:g}자를 읽어야 한다. {int(speed * seconds)}자 안으로 줄인다: {cue.spoken}"


def _changed(before: Cue, after: Cue) -> Iterator[str]:
    if abs(before.start - after.start) > _SAME_TIME or abs(before.end - after.end) > _SAME_TIME:
        yield "시간이 원문과 다르다"
    if before.lines and not after.lines:
        yield f"자막이 비었다: {before.spoken}"
    elif before.lines == after.lines and re.search(r"[A-Za-z]{2}", after.spoken):
        yield f"옮기지 않았다: {after.spoken}"


def _seconds(hours: str | None, minutes: str, seconds: str, fraction: str) -> float:
    return int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds) + int(fraction.ljust(3, "0")) / 1000
