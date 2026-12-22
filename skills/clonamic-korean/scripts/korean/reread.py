"""초안을 문장마다 번호를 붙여 되돌려준다. 어색해 보이는 곳과 확인할 질문을 함께 보여 준다. 글을 고치지는 않는다."""

from __future__ import annotations

import os
import re
from pathlib import Path

from . import facts, height, marks, spelling, words
from . import text as T
from .marks import Mark

# 질문은 한곳에만 둔다. 명령을 실행할 수 없는 환경에서는 모델이 이 파일을 직접 읽는다.
_QUESTIONS = Path(__file__).resolve().parents[2] / "guides" / "reread.md"
_NEEDS_EDITOR = 5
_AGAINST_SOURCE = "원문과 비교"
_FIRST = "위 질문을 문장마다 확인하면서 글을 처음부터 끝까지 다시 쓴다. 표시한 곳은 틀릴 수도 있으니 읽어 보고 판단한다."
_TO_EDITOR = (
    "**다시 쓴 글은 답으로 내지 않는다.** `Skill` 도구로 `clonamic-korean:editor`를 부르면서 <초안> 자리에 바로 써 넣는다. "
    "편집자가 돌려준 글을 <초안>에 넣어 한 번 더 부르고 나서야 완성본이 된다. 플레이북을 따르고 있으면 거기 적힌 만큼 맡긴다."
)
_TO_SECOND_READING = "**다시 쓴 글은 답으로 내지 않는다.** `--again`을 붙여 이 도구에 바로 써 넣는다."
_LAST = (
    "그다음 완성본만 낸다. 완성본의 첫 문장이 곧 답의 첫 문장이다. "
    "앞에 '결과를 정리하고 있습니다' 같은 말을 붙이지 않는다."
)


def report(text: str, source: str | None, *, again: bool, work_report: bool, decided: list[words.Word]) -> str:
    """되읽기 화면 전체. again이면 문장이 아니라 글 전체를 보는 질문을 붙인다."""
    low, height_notes = height.measure(text)
    found = [*marks.spots(text), *low, *spelling.errors(text), *words.broken(text, decided)]
    sections = ["남이 쓴 글을 받았다고 생각하고 처음부터 끝까지 읽는다.", numbered(text, sorted(set(found)))]
    sections += _section("말의 높이", height_notes)
    sections += _section("자주 나온 말", marks.repeated(text))
    if source is not None:
        kept = facts.copied(source, text) + facts.compare(source, text)
        sections += _section(_AGAINST_SOURCE, kept or ["사라지거나 새로 생긴 숫자, 이름, 인용이 없다"])
    sections += [_question(again), _next_step(text, again, work_report)]
    return "\n\n".join(filter(None, sections))


def leads_to_editor(shown: str) -> bool:
    """새로 쓴 글을 되읽고 편집자에게 넘어가는 자리인지 본다. 원문이 있으면 비교한 결과를 읽어야 하므로 뺀다."""
    return _TO_EDITOR in shown and f"\n{_AGAINST_SOURCE}\n" not in shown


def numbered(text: str, found: list[Mark]) -> str:
    """문장마다 번호를 붙이고, 짚은 자리는 그 문장 바로 아래에 적는다. 코드와 표는 첫 줄만 보여 준다."""
    body, waiting = T.mask(text), list(found)
    lines: list[str] = []
    number = 0
    for paragraph in re.finditer(r"(?s)\S.*?(?=\n[ \t]*\n|\Z)", text):
        if lines:
            lines.append("")
        inside = T.sentences(body[paragraph.start() : paragraph.end()])
        if not inside:
            lines.append("  " + paragraph.group().split("\n")[0][:60])
        for sentence in inside:
            number += 1
            start, end = paragraph.start() + sentence.start, paragraph.start() + sentence.end
            lines.append(f"{number}. {T.one_line(text[start:end])}")
            while waiting and waiting[0].start < end:
                lines.append("   ↳ " + describe(text, waiting.pop(0)))
    return "\n".join(lines)


def describe(text: str, mark: Mark) -> str:
    end = mark.end
    if mark.name == height.NAME:
        end += len(re.match(r"[가-힣]*", text[end:]).group())  # 활용한 꼴을 어절 끝까지 보여 준다
    return f"[{mark.name}] {T.one_line(text[mark.start : end], 40)}: {mark.tip}"


def _section(title: str, lines: list[str]) -> list[str]:
    return [title + "\n" + "\n".join("- " + line for line in lines)] if lines else []


def _question(again: bool) -> str:
    if not _QUESTIONS.exists():
        return ""
    by_sentence, whole = re.split(r"(?m)^## .*\n", _QUESTIONS.read_text(encoding="utf-8"))[1:3]
    return (whole if again else by_sentence).strip()


def _next_step(text: str, again: bool, work_report: bool) -> str:
    """조건을 달지 않고 할 일 하나만 말한다. '이런 글이면 …'이라고 쓰면 작은 모델은 초안을 그대로 낸다."""
    if again:
        return _LAST
    if work_report:
        return f"{_FIRST}\n{_TO_SECOND_READING}"
    if len(T.sentences(T.mask(text))) <= _NEEDS_EDITOR:
        return f"{_FIRST} {_LAST}"
    return f"{_FIRST}\n{_TO_EDITOR if _has_editor() else _TO_SECOND_READING}"


def _has_editor() -> bool:
    """새 문맥의 편집자는 Claude Code에서만 부를 수 있다. Claude Code는 명령을 실행할 때 이 변수를 넣어 준다."""
    return bool(os.environ.get("CLAUDECODE"))
