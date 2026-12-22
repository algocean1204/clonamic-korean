"""글이 아닌 곳을 가리고, 문장으로 나누고, 문장 끝의 말투를 알아낸다."""

from __future__ import annotations

import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

FORMAL, POLITE, PLAIN, ASKING = "합니다체", "해요체", "한다체", "~하세요"
RIEUL = 8  # 받침 'ㄹ'의 차례. 조사 '로'는 'ㄹ' 받침 뒤에서도 '로'다.
BIEUP = 17  # 받침 'ㅂ'의 차례. 합니다체의 '-ㅂ니다'를 '아니다, 다니다'와 가른다.

# 앞의 셋은 통째로 비우고, 문장 안에 있는 코드와 링크는 '¤'로 바꾼다.
# 문장 안의 것까지 비우면 코드로 시작하는 문장의 앞이 잘린다.
_NOT_PROSE = [
    (re.compile(r"(?s)\A---\n.*?\n---\n"), " "),
    (re.compile(r"(?ms)^```.*?^```"), " "),
    (re.compile(r"(?m)^\|?[\s:|-]+\|[\s:|-]*$"), " "),
    (re.compile(r"`[^`\n]+`"), "¤"),
    (re.compile(r"https?://[^\s)\]>]+"), "¤"),
]
_QUOTED = re.compile(r"(?m)^\s*>.*$|\"[^\"\n]*\"|“[^”\n]*”|(?<!\w)'[^'\n]+'|‘[^’\n]*’")
_SENTENCE = re.compile(r"[^\s](?:[^.!?…\n]|[.](?=\S))*(?:[.!?…]+[\"'”’)]*|(?=\n)|\Z)")
_PARTICLE = re.compile(
    r"(?:에서는|에서도|으로는|로는|에게는|이라는|이라고|으로도|까지는|부터는|이나마|에서|에게|에는|에도|으로"
    r"|라는|라고|이라|까지|부터|처럼|보다|마다|이나|이며|하고|와는|과는|은|는|이|가|을|를|에|로|와|과|의|도|만|나|며)$"
)


class UnreadableText(Exception):
    """받은 글을 읽을 수 없다. 이유를 한 줄로 알리고 끝낸다."""


@dataclass(frozen=True)
class Sentence:
    start: int
    text: str

    @property
    def end(self) -> int:
        return self.start + len(self.text)


def read(path: str) -> str:
    """파일이나 표준 입력('-')에서 글을 읽는다. 줄바꿈은 '\\n'으로 맞추고, 앞뒤의 빈 줄은 뗀다."""
    try:
        raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise UnreadableText(f"글을 읽지 못했다: {error}") from error
    return raw.replace("\r\n", "\n").strip("\n") + "\n"


def mask(text: str) -> str:
    """코드, 링크, 표의 구분선, 머리말을 같은 길이로 가린다. 길이가 같아서 찾은 자리를 원래 글에서 바로 쓸 수 있다."""
    for pattern, filler in _NOT_PROSE:
        text = pattern.sub(lambda found: re.sub(r"[^\n]", filler, found.group()), text)
    return text


def mask_quotes(text: str, filler: str = " ") -> str:
    """인용한 말을 가린다. 남이 한 말의 말투나 단어는 따지지 않는다. 빈칸까지 살피는 검사에서는 filler를 '¤'로 준다."""
    return _QUOTED.sub(lambda found: filler * len(found.group()), text)


def sentences(text: str) -> list[Sentence]:
    """한글이 든 문장을 차례대로 돌려준다. 줄이 바뀌어도 문장이 끝난 것으로 본다."""
    return [
        Sentence(found.start(), found.group())
        for found in _SENTENCE.finditer(text)
        if re.search(r"[가-힣]", found.group())
    ]


def tone(sentence: str) -> str | None:
    """문장 끝의 말투. '~하세요, ~할까요?'는 합니다체 글에도 해요체 글에도 나오므로 따로 돌려준다."""
    ending = re.sub(r"[^가-힣]+$", "", re.sub(r"\([^)]*\)\s*[.!?…]*$", "", sentence))
    if ending.endswith("시오") or (ending[-2:] in ("니다", "니까") and _final(ending[-3:-2]) == BIEUP):
        return FORMAL
    if re.search(r"(?:세요|까요|주시겠어요|실래요)$", ending):
        return ASKING
    if re.search(r"(?:요|죠)$", ending):
        return POLITE
    if ending.endswith("다") and not ending.endswith("보다"):
        return PLAIN
    return None


def main_tone(body: list[Sentence]) -> str | None:
    """글에서 가장 많이 쓴 말투."""
    counted = Counter(POLITE if found == ASKING else found for found in map(tone, (one.text for one in body)) if found)
    return counted.most_common(1)[0][0] if counted else None


def strip_particle(word: str) -> str:
    return _PARTICLE.sub("", word)


def _final(syllable: str) -> int:
    """받침의 차례. 받침이 없거나 한글이 아니면 0이다."""
    return (ord(syllable) - ord("가")) % 28 if "가" <= syllable <= "힣" else 0


def has_final(syllable: str) -> bool:
    """받침이 있는 글자인가."""
    return _final(syllable) != 0


def quoted(word: str, particles: str) -> str:
    """따옴표를 붙인 말에 받침에 맞는 조사를 단다. particles는 '을/를'처럼 받침이 있을 때 쓰는 것을 앞에 적는다."""
    with_final, without = particles.split("/")
    last = word.rstrip()[-1:]
    if not "가" <= last <= "힣":
        return f"'{word}'{with_final}({without})"
    final = has_final(last) and not (with_final == "으로" and _final(last) == RIEUL)
    return f"'{word}'{with_final if final else without}"


def one_line(text: str, limit: int | None = None) -> str:
    joined = " ".join(text.split())
    return joined if limit is None or len(joined) <= limit else joined[:limit] + "…"
