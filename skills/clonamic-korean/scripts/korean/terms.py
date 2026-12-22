"""한 대상을 여러 가지로 적은 곳을 찾는다. 긴 글이나 번역을 마친 다음에 쓴다."""

from __future__ import annotations

import re
from collections import Counter

from . import text as T
from .spelling import LOANWORDS

_WORD = re.compile(r"[가-힣A-Za-z][가-힣A-Za-z0-9]*")
_GLOSS = re.compile(r"([가-힣]{2,})\(([A-Za-z][A-Za-z0-9 .+#-]*)\)")


def variants(text: str) -> list[str]:
    """표기가 갈린 말을 한 줄씩 알려 준다."""
    body = T.mask(text)
    return [*_spacing(body), *_loanwords(body), *_glosses(body)]


def _spacing(body: str) -> list[str]:
    """'오픈소스'와 '오픈 소스'처럼 띄어쓰기만 다른 말."""
    single: Counter[str] = Counter()
    pairs: Counter[tuple[str, str]] = Counter()
    for sentence in T.sentences(body):
        words = [(hit.start(), hit.end(), hit.group()) for hit in _WORD.finditer(sentence.text)]
        single.update(T.strip_particle(word) for _, _, word in words)
        for (_, end, word), (start, _, following) in zip(words, words[1:]):
            tail = T.strip_particle(following)
            if sentence.text[end:start] == " " and len(word) > 1 and len(tail) > 1:
                pairs[word, tail] += 1
    lines = []
    for (first, second), apart in pairs.most_common():
        together = single[first + second]
        if together:
            lines.append(f"'{first}{second}' {together}번, '{first} {second}' {apart}번: 띄어쓰기를 하나로 맞춘다")
    return lines


def _loanwords(body: str) -> list[str]:
    lines = []
    for common, standard in LOANWORDS:
        used, right = body.count(common), body.count(standard)
        if used and right:
            lines.append(f"'{common}' {used}번, '{standard}' {right}번: 표기를 하나로 맞춘다. 표준은 '{standard}'이다")
    return lines


def _glosses(body: str) -> list[str]:
    """'컨테이너(container)'처럼 한 번 밝혀 적은 말을 뒤에서 다시 밝히거나 원어로 적은 곳."""
    pairs = Counter((hit.group(1), hit.group(2)) for hit in _GLOSS.finditer(body))
    outside = re.sub(r"\([^)\n]*\)", " ", body)
    lines = []
    for (korean, original), times in pairs.items():
        if times > 1:
            lines.append(f"'{korean}({original})'처럼 원어를 밝힌 곳이 {times}번이다: 처음 한 번만 함께 적는다")
        alone = len(re.findall(rf"(?<![A-Za-z]){re.escape(original)}(?![A-Za-z])", outside))
        if alone:
            lines.append(f"{T.quoted(korean, '이라고/라고')} 밝혀 적은 말을 '{original}'(으)로 {alone}번 적었다: 하나로 맞춘다")
    return lines
