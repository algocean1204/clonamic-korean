"""말의 높이를 잰다. 고유어 동사가 너무 많으면 아이에게 풀어 말하는 것처럼 들리고, 한자어 동사만 이어지면 설명서처럼 들린다."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from . import text as T
from .marks import Mark

NAME = "낮춘 말"


@dataclass(frozen=True)
class Range:
    """한자어 동사가 이 비율(%)보다 적으면 가볍게, 많으면 딱딱하게 들린다.

    사람이 쓴 글은 합니다체 90, 한다체 75, 해요체 60% 안팎이다. 그런데 AI의 글을 거기까지 올리면
    문장이 피동과 명사로 굳어서, 짚을 때는 goal까지만 올리게 한다.
    """

    floor: int
    goal: int
    ceiling: int


_RANGES = {T.FORMAL: Range(55, 80, 100), T.PLAIN: Range(55, 70, 100), T.POLITE: Range(25, 45, 75)}
_ENOUGH_VERBS = 4

_ALONE = r"(?<![가-힣])"
_ENDING = r"(?=[고는면며지다기던려세시니므자]|거나|도록|게 )"
# '글을 쓰다, 안경을 쓰다, 신경을 쓰다'와 '사람이 쓴 글'은 '사용하다'로 바꿀 수 없다.
_NOT_USING = "".join(
    f"(?<!{before})"
    for before in (
        "글", "글을 ", "메일을 ", "편지를 ", "문장을 ", "안경을 ", "모자를 ", "마스크를 ",
        "신경을 ", "신경 ", "힘을 ", "애를 ", "애 ", "답을 ", "글 ",
    )
)  # fmt: skip
_TROUBLE = "문제|오류|에러|장애|버그|비용|손해|피해|부작용|지연|사고|충돌|누수|차질|화재|누락|통증|질환|오차|갈등|분쟁|현상|상황"
_PASSED = "인자|값|매개변수|데이터|파라미터|객체|정보|옵션|결과|요청|자료|서류|파일|함수"
_RUN = "스크립트|코드|테스트|서버|프로그램|배치|쿼리|빌드|작업|크론|명령|앱|서비스"

# (고유어 동사의 꼴, 설명하는 글에서 사람이 쓰는 말). 사람과 AI가 쓰는 비율이 크게 다른 것만 넣었다.
_NATIVE_VERBS = [
    (
        _NOT_USING + rf"{_ALONE}(?:쓰{_ENDING}|쓸(?! ?데|모)|쓴(?! ?(?:맛|글|답|문장|문서|메일|편지|사람))|씁|썼|써(?=서|도|야|요|[ ,.]))",
        "사용하다, 이용하다, 활용하다",
    ),
    (rf"{_ALONE}(?:쓰이|쓰인|쓰일|쓰임|쓰입|쓰여|쓰였)(?!어? ?있)", "사용되다, 활용되다"),
    (rf"{_ALONE}(?:고르(?=[고는면며다기던려세시니므]|거나|도록)|고른|고를|고릅|골라|골랐)", "선택하다"),
    (rf"{_ALONE}(?:고치{_ENDING}|고친|고칠|고칩|고쳐|고쳤)", "수정하다, 변경하다"),
    (rf"{_ALONE}(?:바꾸{_ENDING}|바꾼|바꿀|바꿉|바꿔|바꿨|바뀌|바뀐|바뀔|바뀝)", "변경하다, 변환하다, 달라지다"),
    (
        rf"(?:{_TROUBLE})[가이도은는] ?(?:생기|생긴|생길|생깁|생겨|생겼|일어나|일어난|일어날|일어납|일어났)",
        "발생하다",
    ),
    (rf"{_ALONE}(?:막[고는으기을지습자]|막아|막았|막은)", "방지하다, 차단하다, 예방하다"),
    (rf"{_ALONE}(?:지우{_ENDING}|지운|지울|지웁|지워|지웠)", "삭제하다, 제거하다"),
    (rf"{_ALONE}(?:붙이{_ENDING}|붙인|붙일|붙입|붙여|붙였|보태{_ENDING}|보탠|보탤|보탭|보탰)", "추가하다"),
    (
        rf"(?:{_PASSED})(?:[를을은는]|로|으로|에)? ?(?:넘기{_ENDING}|넘긴|넘길|넘깁|넘겨|넘겼)"
        rf"|{_ALONE}(?:건네|건넨|건넬|건넵|건넸)",
        "전달하다",
    ),
    (rf"{_ALONE}(?:멈추{_ENDING}|멈춘|멈출|멈춥|멈춰|멈췄)", "중단하다, 중단되다, 정지하다"),
    (rf"(?<=[로에] )(?:옮기{_ENDING}|옮긴|옮길|옮깁|옮겨|옮겼)", "이동하다, 이전하다"),
    (rf"(?<!따)(?:뜻하{_ENDING}|뜻한|뜻할|뜻합|뜻해|뜻했)", "의미하다"),
    (r"알맞", "적절하다, 적합하다"),
    (rf"(?:데이터|로그|정보|자료|통계|지표|의견)[를을] ?(?:모으|모은|모을|모읍|모아|모았)", "수집하다"),
    (
        rf"(?:{_RUN})[를을이가은는] ?(?:돌리|돌린|돌릴|돌립|돌려|돌렸|돌[고면아았]|도는|돕니)",
        "실행하다, 실행되다, 작동하다",
    ),
]
_SINO_VERB = re.compile(
    "(?:사용|이용|활용|선택|수정|변경|변환|전환|교체|발생|방지|차단|예방|삭제|제거|제외|추가|전달"
    "|중단|정지|중지|이동|이전|의미|적절|적합|수집|실행|작동|동작)"
    "(?:하|한|할|함|합|해|했|되|된|될|됨|됩|돼|됐|시[키킨킬킵켜켰])"
)
# 요즘 글에서 거의 쓰지 않는 말
_RARE = [
    (r"낱말", "단어"),
    (r"까닭", "이유"),
    (r"되풀이", "반복"),
    (r"견주|견줘|견줄|견준", "비교하다"),
]
# 문서에서 쓰는 말. 사람이 쓴 글에서는 150어절에 0.3번쯤 나온다.
_WRITTEN = re.compile(
    r"(?<![가-힣])(?:현재|별도로|별도의|추후|금일|상기)(?![가-힣])"
    r"|(?:[가-힣](?<=[한된간온난은친인])) 후(?:에|에는|,)?(?= )"
)


def measure(text: str) -> tuple[list[Mark], list[str]]:
    """바꿀 만한 고유어 동사와, 글 전체의 높이에 대해 알릴 말을 돌려준다."""
    body = T.mask_quotes(T.mask(text))
    marks = [
        Mark(hit.start(), hit.end(), NAME, f"'{tip}'을/를 쓴다") for pattern, tip in _RARE for hit in re.finditer(pattern, body)
    ]
    tone = T.main_tone(T.sentences(body))
    if tone is None:
        return marks, []
    native = sorted(
        Mark(hit.start(), hit.end(), NAME, tip) for pattern, tip in _NATIVE_VERBS for hit in re.finditer(pattern, body)
    )
    picked, notes = _judge(tone, native, len(_SINO_VERB.findall(body)))
    return marks + picked, notes + _written_words(tone, body)


def _judge(tone: str, native: list[Mark], sino: int) -> tuple[list[Mark], list[str]]:
    total, allowed = len(native) + sino, _RANGES[tone]
    if total < _ENOUGH_VERBS:
        return [], []
    share = 100 * sino / total
    counted = f"고유어 동사 {len(native)}번, 한자어 동사 {sino}번이라 {tone} 글치고"
    if share < allowed.floor:
        picked = _pick_varied(native, max(1, math.ceil(allowed.goal * total / 100) - sino))
        note = (
            f"{counted} 가볍게 들린다. 표시한 {len(picked)}곳을 바꾸고 나머지는 그대로 둔다. 모두 바꾸면 딱딱해진다. "
            "친구에게 보내는 글이나 몸으로 하는 일이면 바꾸지 않는다."
        )
        return picked, [note]
    if share > allowed.ceiling:
        note = f"{counted} 딱딱하다. 용어에 붙은 동사만 두고, 몇 곳은 '쓰다, 바꾸다, 넣다'처럼 말할 때 쓰는 동사로 푼다."
        return [], [note]
    return [], []


def _pick_varied(native: list[Mark], count: int) -> list[Mark]:
    """같은 말만 여러 번 바꾸지 않도록 서로 다른 말부터 돌아가며 고른다."""
    seen: Counter[str] = Counter()
    turns = []
    for mark in native:
        turns.append((seen[mark.tip], mark))
        seen[mark.tip] += 1
    return [mark for _, mark in sorted(turns)[:count]]


def _written_words(tone: str, body: str) -> list[str]:
    words = [T.one_line(hit.group()) for hit in _WRITTEN.finditer(body)]
    if tone == T.PLAIN or len(words) < max(2, len(body.split()) // 120):
        return []
    listed = ", ".join(dict.fromkeys(words))
    return [
        f"문서에서 쓰는 말이 {len(words)}번 나온다({listed}). 질문에 하는 답이나 작업 보고라면 "
        "'지금, 따로, ~하고 나서'로 바꾸거나 뺀다. 문서나 안내문이면 그대로 둔다."
    ]
