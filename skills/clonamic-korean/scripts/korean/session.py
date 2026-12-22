"""세션을 시작할 때 훅이 모델에게 알려 줄 말과, 되읽기를 얼마나 할지 정하는 설정."""

from __future__ import annotations

import json
from pathlib import Path

from . import voice, words

OFF, QUICK, NORMAL, CAREFUL = "끔", "빠르게", "보통", "꼼꼼하게"
SPEEDS = {
    OFF: "세션을 시작할 때 아무것도 알리지 않는다. 스킬을 직접 부를 때만 쓴다",
    QUICK: "원칙만 지켜서 한 번에 쓴다. 되읽기와 편집자를 건너뛴다",
    NORMAL: "되읽고, 편집자에게 맡긴 다음에 낸다(기본값)",
    CAREFUL: "거기에 독자까지 거친다. 남에게 보낼 중요한 글에 알맞다",
}
_ALWAYS = Path(__file__).resolve().parents[4] / "rules" / "always.md"
_OUTPUT_LIMIT = 9500  # Codex는 훅의 출력을 1만 바이트에서 자른다.


def speed() -> str:
    try:
        saved = json.loads(_settings_file().read_text(encoding="utf-8")).get("speed")
    except (OSError, ValueError, AttributeError):
        return NORMAL
    return saved if saved in SPEEDS else NORMAL


def set_speed(name: str) -> None:
    path = _settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"speed": name}, ensure_ascii=False) + "\n", encoding="utf-8")


def chosen_speed() -> str:
    """사용자가 기본값이 아닌 속도를 골랐을 때 모델에게 할 말."""
    return f"사용자가 되읽기 속도를 '{speed()}'로 정했다. {SPEEDS[speed()]}."


def opening(start: Path) -> str:
    """세션 첫머리에 넣을 글. 기본 규칙 뒤에 사용자가 정한 것을 붙인다."""
    chosen = speed()
    if chosen == OFF:
        return ""
    text = _ALWAYS.read_text(encoding="utf-8").split("---\n", 2)[2].strip()  # 머리말은 Antigravity가 읽는다
    if chosen != NORMAL:
        # 스킬을 열어 순서를 거치라는 첫 문단 바로 뒤에 둔다. 멀리 떨어뜨려 놓으면 첫 문단이 이긴다.
        title, first, rest = text.split("\n\n", 2)
        text = "\n\n".join([title, first, chosen_speed(), rest])
    if voice.card_file().is_file():
        text += (
            "\n\n사용자의 이름으로 나가는 글(메일, 자기소개서, 칼럼)을 쓸 때는 "
            f"`{voice.card_file()}`에 있는 말투 카드를 먼저 읽고 그 말투로 쓴다."
        )
    return text + _decided(start, _OUTPUT_LIMIT - len(text.encode())) + "\n"


def _decided(start: Path, room: int) -> str:
    """정한 말을 자리가 되는 만큼 붙인다. 넘치면 나머지를 보는 법을 알려 준다."""
    listed = words.load(start)
    if not listed:
        return ""
    title = "\n\n사용자가 정한 말이다. 다른 규칙보다 먼저 따른다.\n"
    more = "\n- 더 있다. `kor.py words`로 모두 볼 수 있다."
    lines: list[str] = []
    for word in listed:
        line = "- " + word.sentence()
        if len((title + "\n".join([*lines, line]) + more).encode()) > room:
            return title + "\n".join(lines) + more
        lines.append(line)
    return title + "\n".join(lines)


def _settings_file() -> Path:
    return words.home() / "settings.json"
