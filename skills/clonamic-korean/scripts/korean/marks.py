"""문장에서 어색해 보이는 자리를 찾는다. 사람이 쓴 글에서는 거의 걸리지 않는 꼴만 모았다."""

from __future__ import annotations

import re
from bisect import bisect
from collections import Counter
from dataclasses import dataclass

from . import text as T

_SAME_SENTENCE = r"[^.!?\n]"
_SENTENCE_HEAD = r"(?:(?<=[.!?] )|(?<=\n)|\A)"


@dataclass(frozen=True, order=True)
class Mark:
    start: int
    end: int
    name: str
    tip: str


# (이름, 꼴, 도움말). 한 번만 나와도 짚는다.
_SPOTS = [
    (
        "호응",
        rf"[가-힣]*[한된는은진간온난친인선운린킨긴] 데(?:는|에는|엔) {_SAME_SENTENCE}*?때문(?:이|입)",
        "'~한 데는 ~ 때문이다'는 앞뒤가 어긋난다. '~한 데는 ~도 한몫했다'나 '~해서 ~했다'로 쓴다",
    ),
    (
        "겹말",
        r"(?:약|대략) ?[\d,.]+ ?[가-힣%℃A-Za-z]{0,4} ?(?:정도|가량|쯤|안팎|내외)",
        "'약'과 '정도' 가운데 하나만 쓴다",
    ),
    (
        "겹말",
        rf"가장 먼저{_SAME_SENTENCE}*?(?:가장|먼저)",
        "'먼저'나 '가장'이 겹쳤다",
    ),
    (
        "겹말",
        r"(?:되어|보여|쓰여|불려|잊혀|닫혀|놓여|나뉘어|읽혀|짜여|담겨|묶여)(?:지|진|져|졌|집)",
        "피동이 겹쳤다. '된다, 보인다, 쓰인다'로 쓴다",
    ),
    (
        "옮긴 말",
        r"[가-힣]+(?:할|될|볼|쓸) 수 있(?:도록|게) (?:해|도와|하여) ?(?:줍|준|주|줘)",
        "사물이 사람에게 해 준다는 꼴이다. '~하면 ~할 수 있다'로 쓴다",
    ),
    (
        "옮긴 말",
        r"[가-힣]+(?:한|은|운|진|된) 것이 되(?:고|었|어|는)",
        "'~한 것이 되다'는 옮긴 말투다. '~해지다'로 쓴다",
    ),
    (
        "AI 버릇",
        r"[는은한] 데(?:에)? 있(?:다|습니다|어요|는데|으며|고)(?![가-힣])",
        "'핵심은 ~하는 데 있다' 꼴이다. '~해야 한다', '~이 핵심이다'로 쓴다",
    ),
    (
        "AI 버릇",
        r"[가-힣]+(?:을|를) 지[니닌녔](?:[가-힣]*)|[가-힣]로 삼[가-힣]+|에 놓[인여이][가-힣]*",
        "글에서만 쓰는 무거운 동사다. '있다', '~로 하다', '~이다'로 바꿀 수 있는지 본다",
    ),
    (
        "굳은 말",
        r"방지(?:됩니다|된다|될|됐|되었|돼)[가-힣]*",
        "'방지된다'고는 거의 쓰지 않는다. '막을 수 있다'나 '~하지 않는다'로 쓴다",
    ),
    (
        "굳은 말",
        r"[가-힣]+(?:기|음)[가는도이] 발생[가-힣]*",
        "동작을 명사로 만들었다. '~한다', '~할 수 있다'로 쓴다",
    ),
    (
        "AI 버릇",
        r"좋은 질문|훌륭한 질문|도움이 되(?:셨|었)?(?:길|기를|으면)"
        r"|언제든(?:지)? (?:다시 )?(?:물어|질문|문의|말씀|연락)|(?:더 |추가로 )?궁금한 (?:점|것|게)이? ?있으(?:시)?면"
        r"|(?:알아|살펴)보겠습니다|(?:정리|요약)하자면",
        "챗봇이 버릇처럼 붙이는 말이다. 빼도 되는지 본다",
    ),
    ("AI 버릇", r" [—–] |[가-힣]—", "줄표는 한국 글에서 드물다. 쉼표나 문장으로 바꾼다"),
    (
        "다만",
        _SENTENCE_HEAD + r"다만(?=[ ,])",
        "뒤에 오는 말이 앞말의 조건이나 예외인지 본다. 같은 방향으로 이어지는 말이면 뺀다",
    ),
    ("글자", r"[가-힣][㐀-鿿]+|[㐀-鿿]+[가-힣](?![^(\n]*\))", "한글 단어에 한자가 섞였다"),
]

# (이름, 꼴, 도움말, 몇 번부터). 한 번은 괜찮지만 겹치면 눈에 띈다.
_REPEATED = [
    (
        "다만",
        _SENTENCE_HEAD + r"다만",
        "조건을 다는 곳 하나만 남기고, 나머지는 '~지만, ~는데'로 앞 문장에 잇는다",
        2,
    ),
    (
        "때",
        r"[가-힣](?<=[할될을를릴올일쓸볼알살길질칠]) 때(?:는|에는|도|만)?(?=[ ,])",
        "조건이나 상황을 말하는 곳은 '~하는 경우, ~한 경우, ~하면'으로 바꿀 수 있는지 본다",
        4,
    ),
    (
        "먼저·반면·한편",
        _SENTENCE_HEAD + r"(?:먼저|반면(?:에)?|한편|이처럼)(?=[ ,])",
        "문장 머리의 이음말이다. 없어도 이어지면 뺀다",
        2,
    ),
    (
        "이러한·이때·그 결과",
        r"이처럼|이러한|이때|그 결과|이로 인해|이에 따라|이와 같이|이를 통해|이를 위해",
        "앞말을 받아 정리하는 말이다. 어미로 이을 수 있으면 문장을 잇고, 아니면 '이런, 그러면, 따라서'로 바꾼다",
        2,
    ),
    (
        "~한 뒤",
        r"[가-힣](?<=[한된간온난친은인선]) 뒤(?:에|에는|,)? ",
        "'~하고, ~해서, ~하면'으로 잇는다. 문서라면 '~한 후'로 쓴다",
        1,
    ),
    (
        "그래서",
        _SENTENCE_HEAD + r"그래서",
        "하나만 남긴다. 이유는 앞 문장에 '-아서, -므로'로 잇거나 '따라서'로 바꾼다",
        2,
    ),
    (
        "~됩니다로 맺은 문장",
        r"[가-힣]{2,}(?:됩니다|됐습니다|되었습니다|된다|됐다|되었다)[.!?]",
        "피동이 이어지면 설명서처럼 들린다. 누가 무엇을 하는지로 쓸 수 있는 문장은 '~합니다'로 바꾼다",
        3,
    ),
    ("~만", r"[가-힣0-9](?<![지다])만(?= )", "꼭 한정해야 하는 곳만 남긴다", 4),
    (
        "첫째·둘째",
        _SENTENCE_HEAD + r"(?:첫째|둘째|셋째|넷째|다섯째)(?=[ ,는로])",
        "번호를 붙여 늘어놓으면 요약문처럼 읽힌다. 하나가 다음 것으로 어떻게 이어지는지 써서 문단으로 묶는다",
        2,
    ),
    ("-거든요", r"거든요", "상대가 모르는 이유를 알려 줄 때만 쓴다. 하나만 남긴다", 2),
    ("A가 아니라 B", r"(?:이|가) 아니라(?![가-힣])", "하나만 남기고 나머지는 바로 B를 말한다", 2),
    ("알려 주시면", r"(?:알려|보여|말씀해) 주시면", "되묻는 말은 글 끝에 한 번이면 된다", 2),
    (
        "**제목**: 설명",
        r"(?m)^\s*(?:[-*•]|\d+\.)?\s*\*\*[^*\n]+\*\*\s*[:：]|^\s*(?:[-*•]|\d+\.)\s*\*\*[^*\n]+[:：]\*\*",
        "굵은 제목에 설명을 붙인 틀이 이어진다. 문장으로 풀 수 있는지 본다",
        3,
    ),
]

# 대신 써 준 글과 그 아래 덧붙이는 말을 가르는 가로줄
_RULE = re.compile(r"(?m)^[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*$")
_WORD_EDGE = re.compile(r"^[^0-9A-Za-z가-힣]+|[^0-9A-Za-z가-힣]+$")
_VARIED_ENDING = re.compile(r"(?:거든|는데|은데|ㄴ데|인데|죠|네|까|게|래|거예|든|고|서|니까)요?[.!?…]*$")
_SAME_ENDING_LIMIT = 6


def spots(text: str) -> list[Mark]:
    """문장마다 짚을 자리를 앞에서부터 차례대로 돌려준다."""
    body = T.mask(text)
    found = [
        Mark(hit.start(), hit.end(), name, tip) for name, pattern, tip in _SPOTS for hit in re.finditer(pattern, body)
    ]
    spoken = T.sentences(T.mask_quotes(body))
    mixed = [mark for part in _between_rules(body, spoken) for mark in _mixed_tone(part)]
    return sorted({*found, *mixed, *_same_endings(spoken), *_doubled_words(T.sentences(body))})


def repeated(text: str) -> list[str]:
    """한 번은 괜찮지만 자주 나오면 눈에 띄는 말."""
    body, lines = T.mask(text), []
    for name, pattern, tip, least in _REPEATED:
        count = len(re.findall(pattern, body))
        if count >= least:
            lines.append(f"'{name}' {count}번: {tip}")
    return lines


def _between_rules(text: str, sentences: list[T.Sentence]) -> list[list[T.Sentence]]:
    """가로줄로 나뉜 부분끼리 묶는다. 써 준 글은 한다체이고 덧붙이는 말은 합니다체여도 이상하지 않다."""
    rules = [hit.start() for hit in _RULE.finditer(text)]
    parts: list[list[T.Sentence]] = [[] for _ in range(len(rules) + 1)]
    for sentence in sentences:
        parts[bisect(rules, sentence.start)].append(sentence)
    return parts


def _mixed_tone(body: list[T.Sentence]) -> list[Mark]:
    """글의 말투와 다른 문장. 해요체에 '~하면 됩니다'가 조금 섞이는 것은 자연스러워서 넘어간다."""
    toned = [(sentence, found) for sentence in body if (found := T.tone(sentence.text)) not in (None, T.ASKING)]
    if len(toned) < 4:
        return []
    main, count = Counter(found for _, found in toned).most_common(1)[0]
    others = [sentence for sentence, found in toned if found != main]
    if count < 0.6 * len(toned) or (main == T.POLITE and len(others) <= 0.25 * len(toned)):
        return []
    return [Mark(one.start, one.end, "말투", f"글은 {main}인데 이 문장만 다르다") for one in others[:4]]


def _same_endings(body: list[T.Sentence]) -> list[Mark]:
    """'~어요/~해요'로만 맺은 문장이 길게 이어지는 곳."""
    marks: list[Mark] = []
    run: list[T.Sentence] = []

    def close_run() -> None:
        if len(run) >= _SAME_ENDING_LIMIT:
            tip = f"여기부터 '~어요/~해요'로 맺은 문장이 {len(run)}개 이어진다. 이을 문장은 잇고, 할 일은 '~하세요'로 쓴다"
            marks.append(Mark(run[0].start, run[0].end, "말끝", tip))
        run.clear()

    for sentence in body:
        if T.tone(sentence.text) == T.POLITE and not _VARIED_ENDING.search(sentence.text.strip()):
            run.append(sentence)
        else:
            close_run()
    close_run()
    return marks


def _doubled_words(body: list[T.Sentence]) -> list[Mark]:
    """한 문장 안에서 같은 단어가 조사만 바꿔 바로 반복되는 곳."""
    marks = []
    for sentence in body:
        words = [(hit.start(), _WORD_EDGE.sub("", hit.group())) for hit in re.finditer(r"\S+", sentence.text)]
        for (at, word), (next_at, next_word) in zip(words, words[1:]):
            stem = T.strip_particle(word)
            if len(stem) > 1 and word != next_word and stem == T.strip_particle(next_word):
                start = sentence.start + at
                end = sentence.start + next_at + len(next_word)
                marks.append(Mark(start, end, "반복", f"'{stem}'이/가 바로 반복된다"))
    return marks
