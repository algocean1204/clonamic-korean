"""플레이북(순서가 다르거나 따로 확인할 것이 있는 일)과 길잡이(찾아보는 글)를 이름으로 꺼낸다."""

from __future__ import annotations

from pathlib import Path

_SKILL = Path(__file__).resolve().parents[2]

# 순서를 따르기 직전에 읽어야 지켜지는 것만 플레이북 뒤에 붙인다.
_WHILE_FOLLOWING = """## 순서를 따르는 동안

- 되읽기나 편집자를 처음 부르기 직전에 "초안을 썼습니다. 문장을 다듬겠습니다."처럼 한 줄로 먼저 알린다. 말없이 도구만 이어 부르면 이런 말이 완성본 앞에 끼어든다.
- 완성본은 인용 표시(`>`) 없이 그대로 낸다. 글자 수는 사용자가 제한을 정한 글에서만 알려 준다."""


class UnknownPlaybook(Exception):
    """그런 이름의 글이 없다."""


def titles() -> list[str]:
    return [f"{name}: {path.read_text(encoding='utf-8').splitlines()[0].lstrip('# ')}" for name, path in _files().items()]


def text(names: list[str]) -> str:
    paths = [_find(name) for name in names]
    parts = [path.read_text(encoding="utf-8").rstrip() for path in paths]
    if any(path.parent.name == "playbooks" for path in paths):
        parts.append(_WHILE_FOLLOWING)
    return "\n\n".join(parts)


def _find(name: str) -> Path:
    files = _files()
    path = files.get(Path(name).stem)  # 'playbooks/rewrite.md'라고 적어도 찾는다
    if path is None:
        raise UnknownPlaybook(f"'{name}' 플레이북은 없다. 표에 없는 글은 본체의 '글쓰기' 순서로 쓴다. 있는 이름: {', '.join(files)}")
    return path


def _files() -> dict[str, Path]:
    return {path.stem: path for folder in ("playbooks", "guides") for path in sorted((_SKILL / folder).glob("*.md"))}
