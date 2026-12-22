"""작은 모델이 순서를 건너뛰지 않게 한다. 스킬을 열거나 되읽기를 마친 직후에 훅이 부른다.

작은 모델은 긴 순서를 읽고도 초안을 그대로 답으로 내고, 되읽기의 질문을 받아도 글을 거의 고치지 않는다.
그래서 그 자리에서 다음에 할 일 하나만 짚어 준다. 글은 새 문맥의 편집자가 고친다.
"""

from __future__ import annotations

from . import reread, session

_SMALL_MODEL = "haiku"
_WRITING_SKILL = "clonamic-korean:clonamic-korean"
_AFTER_OPENING = (
    "지금 답을 쓰지 않는다. 표에 있는 일이면 플레이북부터 읽고 거기 적힌 순서대로 한다. "
    "표에 없는 답변이나 글이면 되읽기는 건너뛰고 `Skill` 도구로 `clonamic-korean:editor`를 두 번 부른다. "
    "첫 번째에는 초안을 <초안> 자리에 바로 써 넣고, 두 번째에는 편집자가 돌려준 글을 그대로 넣는다. "
    "두 번째로 돌려받은 글이 완성본이다. 한두 문장으로 끝나는 답만 바로 쓴다."
)
_AFTER_READING = (
    "초안을 받았다. 고칠 곳은 편집자가 찾는다. 답은 아직 쓰지 말고 `Skill` 도구로 `clonamic-korean:editor`를 두 번 부른다. "
    "첫 번째에는 방금 넣은 초안을, 두 번째에는 편집자가 돌려준 글을 <초안> 자리에 그대로 넣는다. "
    "두 번째로 돌려받은 글이 완성본이다. 플레이북을 따르고 있으면 몇 번 맡기고 그다음에 무엇을 할지는 거기 적힌 대로 한다."
)


def next_step(event: dict) -> dict | None:
    """훅이 받은 것을 보고, 작은 모델에게 짚어 줄 것이 있으면 훅의 답을 만든다."""
    if _SMALL_MODEL not in str(event.get("model")):
        return None
    quick = session.speed() == session.QUICK
    if (event.get("tool_input") or {}).get("skill") == _WRITING_SKILL:
        return _answer(additionalContext=session.chosen_speed() if quick else _AFTER_OPENING)
    output = event.get("tool_response")
    if not quick and isinstance(output, dict) and reread.leads_to_editor(str(output.get("stdout"))):
        return _answer(updatedToolOutput={**output, "stdout": _AFTER_READING})
    return None


def _answer(**said: object) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", **said}}
