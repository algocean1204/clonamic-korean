"""새로 쓴 글이 원문의 숫자, 이름, 링크, 코드, 조건을 지켰는지 대조한다."""

from __future__ import annotations

import re
from collections import Counter
from difflib import SequenceMatcher

from . import text as T

_CODE_BLOCK = re.compile(r"(?ms)^```[^\n]*\n(.*?)^```")
_INLINE_CODE = re.compile(r"`([^`\n]+)`")
_LINK = re.compile(r"https?://[^\s)>\]]+")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_LATIN = re.compile(r"[A-Za-z][A-Za-z0-9_.+#/-]*[A-Za-z0-9+#]|[A-Za-z]")
_QUOTE = re.compile(r"“([^”\n]{2,})”|\"([^\"\n]{2,})\"|‘([^’\n]{2,})’|(?<![A-Za-z])'([^'\n]{2,})'")

# 줄어들면 뜻이 바뀌었을 수 있는 말
_MEANING_WORDS = [
    ("부정", r"않|못(?=[하 해했할])|없|아니|말(?:아|고|라|것)|금지|불가"),
    ("한정", r"[가-힣]만(?= )|뿐|반드시|필수|최소|최대|이상|이하|미만|초과|제외|한해|한하여|까지|부터"),
    ("확신의 정도", r"수(?:도)? 있|것 같|듯|아마|대체로|보통|대개|일부|가능성|추정|예상|으로 보|로 보인|편이"),
]
_HEADING_LIKE = re.compile(
    r"(?m)^\s*(?:#{1,6} |\*\*[^*\n]+\*\*\s*$|(?:[-*•]|\d+\.)?\s*\*\*[^*\n]+\*\*)"
)
_LIST_ITEM = re.compile(r"(?m)^\s*(?:[-*•]|\d+\.)\s")


def collect(text: str) -> dict[str, Counter[str]]:
    """바뀌면 안 되는 것을 종류별로 모은다."""
    code = Counter(_INLINE_CODE.findall(text)) + Counter(block.strip() for block in _CODE_BLOCK.findall(text))
    prose = re.sub(r"https?://\S+", " ", _INLINE_CODE.sub(" ", _CODE_BLOCK.sub(" ", text)))
    quotes = (part.strip() for groups in _QUOTE.findall(prose) for part in groups if part)
    return {
        "숫자": Counter(number.replace(",", "").rstrip(".") for number in _NUMBER.findall(prose)),
        "영문": Counter(_LATIN.findall(prose)),
        "코드": code,
        "링크": Counter(_LINK.findall(text)),
        "인용": Counter(quotes),
    }


def compare(source: str, result: str, *, translated: bool = False) -> list[str]:
    """원문과 달라진 것을 한 줄씩 알려 준다. 번역이면 언어가 달라서 뜻이 없는 항목은 건너뛴다."""
    before, after, lines = collect(source), collect(result), []
    for kind in ("숫자", "코드", "링크") if translated else before:
        gone = [item for item in before[kind] if item not in after[kind]]
        added = [item for item in after[kind] if item not in before[kind]]
        if gone:
            lines.append(f"{kind}: 원문에만 있음 → {', '.join(T.one_line(item, 60) for item in gone[:12])}")
        if added:
            lines.append(f"{kind}: 새로 생김 → {', '.join(T.one_line(item, 60) for item in added[:12])}")
    return lines if translated else lines + _changed_meaning(T.mask(source), T.mask(result))


def copied(source: str, result: str) -> list[str]:
    """원문을 거의 그대로 옮긴 문장과, 원문에서 그대로 따라온 소제목·목록 틀."""
    old = [T.one_line(sentence.text) for sentence in T.sentences(T.mask(source))]
    new = [T.one_line(sentence.text) for sentence in T.sentences(T.mask(result))]
    same = [
        number
        for number, sentence in enumerate(new, 1)
        if len(sentence) > 12 and any(SequenceMatcher(None, before, sentence).ratio() >= 0.88 for before in old)
    ]
    lines = []
    if len(same) >= 2:
        numbers = ", ".join(map(str, same[:15]))
        lines.append(
            f"원문을 거의 그대로 둔 문장 {len(same)}개({numbers}번). "
            "이미 자연스러운 문장만 두고, 나머지는 원문을 보지 말고 내용만 가지고 새로 쓴다"
        )
    headings, items = len(_HEADING_LIKE.findall(result)), len(_LIST_ITEM.findall(result))
    source_frame = len(_HEADING_LIKE.findall(source)) + len(_LIST_ITEM.findall(source))
    if source_frame >= 4 and headings + items >= 0.7 * source_frame:
        lines.append(
            f"소제목과 목록이 원문 그대로다(굵은 제목 {headings}개, 목록 {items}줄). "
            "설명이나 상담이면 문단으로 푼다. 절차, 비교표, 공지, README이면 둔다"
        )
    return lines


def _changed_meaning(source: str, result: str) -> list[str]:
    lines = []
    for kind, pattern in _MEANING_WORDS:
        before, after = len(re.findall(pattern, source)), len(re.findall(pattern, result))
        if before - after >= 2 or (before and not after):
            lines.append(f"{kind}을 나타내는 말: {before}곳 → {after}곳. 빠진 조건이 없는지 본다")
    gone = [word for word in _nouns(source) if word not in result]
    added = [word for word in _nouns(result) if word not in source]
    if gone:
        lines.append(f"사라진 말: {', '.join(gone[:20])}")
    if added:
        lines.append(f"새로 생긴 말: {', '.join(added[:20])}. 원문에 없던 내용을 보탠 것인지 본다")
    return lines


def _nouns(text: str) -> list[str]:
    """명사로 보이는 말. 사전이 없으므로 조사가 붙은 두 글자 이상의 한글만 센다. 자주 나온 말부터 돌려준다."""
    found: Counter[str] = Counter()
    for word in re.findall(r"[가-힣A-Za-z0-9]+", text):
        stem = T.strip_particle(word)
        if stem != word and len(stem) > 1 and re.fullmatch(r"[가-힣]+", stem):
            found[stem] += 1
    return [word for word, _ in found.most_common()]
