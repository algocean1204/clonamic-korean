"""글쓴이의 버릇을 숫자로 잰다. 말투 카드를 만들 때 근거로 쓰고, 새로 쓴 글이 그 말투에 맞는지 비교할 때도 쓴다."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median

from . import text as T
from . import words

ENOUGH_SENTENCES = 30
_SHORT, _LONG = 5, 20

# 문장 100개에 몇 번 나오는지 세는 것
_HABITS = {
    "쉼표": r"[가-힣],",
    "'-고, -며'로 잇기": r"[가-힣](?:고|며)(?=[ ,])",
    "'-아서, -(으)니까'로 잇기": r"[가-힣](?<=[아어여해와워려져라]서)(?=[ ,])|[가-힣]니까?(?=[ ,])",
    "'-는데, -지만'으로 잇기": r"[가-힣](?:는데|은데|인데|한데|던데|지만)(?=[ ,])",
    "'-(으)면'으로 잇기": r"[가-힣]면(?=[ ,])",
    "'것'": r"(?<![가-힣])(?:것|거|게|걸|건)(?=[이은을도과 ,.])",
    "느낌표": r"!",
    "물음표": r"\?",
    "말줄임표": r"…|\.{2,}",
    "물결표": r"[가-힣]~",
    "ㅋㅋ, ㅎㅎ, ㅠㅠ": r"[ㅋㅎㅠㅜ]+",
    "이모지": r"[\U0001F300-\U0001FAFF☀-➿]",
    "괄호": r"\(",
    "따옴표": r"[\"“]",
}
_OPENERS = re.compile(
    r"\s*(그런데|근데|그래서|그러나|하지만|그리고|그러니까|그러면|그럼|그렇지만|그래도|또한|또|게다가|다만|물론|사실|아무튼|어쨌든|특히|한편|반면|예를 들어|즉|결국|먼저|우선|일단|이제)(?=[ ,])"
)
_COMMON = set(
    "있는 있다 있고 없는 없다 하는 하고 해서 하면 했다 그런 이런 저런 그리고 하지만 그래서 그런데 때문 정도 경우 우리 그것 이것 모든 많은 "
    "다른 같은 같다 위해 통해 대한 가장 다시 지금 정말 매우 아주 조금 바로 이미 아직 함께 또한 것이 것은 것을 수도 않고 않는 않다 된다 되는 "
    "합니다 입니다 있습니다 없습니다 됩니다 했습니다 있어요 해요 그렇게 이렇게 어떻게 무엇 사람 시간 생각 오늘 하나".split()
)


@dataclass(frozen=True)
class Profile:
    sentences: int
    tones: Counter[str]
    lengths: list[int]
    paragraph_sentences: float
    habits: dict[str, float]
    openers: Counter[str]
    endings: Counter[str]
    words: list[tuple[str, int]]

    @property
    def short_share(self) -> float:
        return sum(length <= _SHORT for length in self.lengths) / len(self.lengths)

    @property
    def long_share(self) -> float:
        return sum(length >= _LONG for length in self.lengths) / len(self.lengths)


def card_file() -> Path:
    """사용자의 말투 카드를 두는 곳."""
    return words.home() / "voice.md"


def measure(texts: list[str]) -> Profile | None:
    """글 여러 편을 한 사람의 글로 보고 잰다. 한국어 문장이 하나도 없으면 None."""
    bodies = [T.mask(text) for text in texts]
    spoken = [sentence.text for body in bodies for sentence in T.sentences(body)]
    if not spoken:
        return None
    joined = "\n".join(bodies)
    paragraphs = [len(T.sentences(block)) for block in re.split(r"\n[ \t]*\n", joined)]
    counted = Counter(T.strip_particle(word) for word in re.findall(r"[가-힣]{2,}", joined))
    return Profile(
        sentences=len(spoken),
        tones=Counter(found for found in map(_tone, spoken) if found),
        lengths=[len(sentence.split()) for sentence in spoken],
        paragraph_sentences=mean([count for count in paragraphs if count] or [1]),
        habits={name: 100 * len(re.findall(pattern, joined)) / len(spoken) for name, pattern in _HABITS.items()},
        openers=Counter(hit[1] for sentence in spoken if (hit := _OPENERS.match(sentence))),
        endings=Counter(_ending(sentence) for sentence in spoken),
        words=[(word, count) for word, count in counted.most_common(60) if count > 2 and _is_content(word)][:15],
    )


def report(profile: Profile) -> list[str]:
    total = sum(profile.tones.values()) or 1
    tones = ", ".join(f"{name} {100 * count / total:.0f}%" for name, count in profile.tones.most_common())
    habits = ", ".join(f"{name} {rate:.0f}" for name, rate in profile.habits.items() if rate >= 1)
    lines = [
        f"문장 {profile.sentences}개, 말투: {tones or '알 수 없음'}",
        f"문장 길이: 평균 {mean(profile.lengths):.0f}어절, 가운데값 {median(profile.lengths):.0f}어절. "
        f"{_SHORT}어절 이하 {100 * profile.short_share:.0f}%, {_LONG}어절 이상 {100 * profile.long_share:.0f}%",
        f"한 문단에 문장 {profile.paragraph_sentences:.1f}개",
        f"문장 100개에 나오는 횟수: {habits}",
        f"문장을 시작하는 말: {_top(profile.openers, 8) or '이음말 없이 시작한다'}",
        f"문장을 맺는 말: {_top(profile.endings, 12)}",
        f"자주 쓰는 말: {', '.join(word for word, _ in profile.words) or '뚜렷한 것이 없다'}",
    ]
    if profile.sentences < ENOUGH_SENTENCES:
        lines.append(f"문장이 {ENOUGH_SENTENCES}개보다 적어 버릇이라고 말하기 어렵다. 글을 더 받는다")
    return lines


def compare(owner: Profile, draft: Profile) -> list[str]:
    """새로 쓴 글이 글쓴이의 버릇과 눈에 띄게 다른 점."""
    lines = []
    owner_tone, draft_tone = (max(one.tones, key=one.tones.get, default=None) for one in (owner, draft))
    if owner_tone and draft_tone and owner_tone != draft_tone:
        lines.append(f"말투: 평소에는 {owner_tone}인데 이 글은 {draft_tone}다")
    usual, now = mean(owner.lengths), mean(draft.lengths)
    if abs(usual - now) > 0.3 * usual:
        lines.append(f"문장 길이: 평소 평균 {usual:.0f}어절인데 이 글은 {now:.0f}어절이다")
    for name, rate in owner.habits.items():
        current = draft.habits[name]
        if abs(rate - current) >= 15 and (max(rate, current) >= 2 * min(rate, current)):
            lines.append(f"{name}: 평소 문장 100개에 {rate:.0f}번인데 이 글은 {current:.0f}번이다")
    strange = [word for word in draft.openers if word not in owner.openers]
    if strange and owner.sentences >= ENOUGH_SENTENCES:
        lines.append(f"평소에 쓰지 않던 말로 시작한 문장이 있다: {', '.join(strange)}")
    return lines


def _tone(sentence: str) -> str | None:
    found = T.tone(sentence)
    return T.POLITE if found == T.ASKING else found or ("반말·개조식" if re.search(r"[가-힣][.!?~]*$", sentence) else None)


def _ending(sentence: str) -> str:
    word = re.sub(r"[^가-힣]+$", "", sentence).rsplit(" ", 1)[-1]
    return "-" + word[-3:] if len(word) > 3 else word


def _is_content(word: str) -> bool:
    return len(word) > 1 and word not in _COMMON and not word.endswith(("다", "요", "고", "서", "면", "는", "은", "게", "지"))


def _top(counted: Counter[str], limit: int) -> str:
    return ", ".join(f"{name}({count})" for name, count in counted.most_common(limit))
