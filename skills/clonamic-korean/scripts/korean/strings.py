"""화면 문구 파일을 검사한다. 변수와 태그가 빠지지 않았는지, 변수 뒤의 조사가 맞는지, 말투가 섞이지 않았는지 본다."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

from . import text as T

# {name}, {{name}}, ${name}, %{name}, {count, plural, …}는 이름만, %s와 %1$d는 그대로 센다.
_VARIABLE = re.compile(r"[$%]?\{\{?\s*([\w.]+)\s*(?=[},])|(%(?:\d+\$)?[-+0-9.]*[sdifu@])|(</?[A-Za-z][\w-]*)")
_FIXED_PARTICLE = re.compile(
    r"(?:\}\}?|%(?:\d+\$)?[-+0-9.]*[sdifu@])[\"'”’]?(을|를|은|는|이|가|과|와|으로|로)(?=[ ,.!?\n]|$)"
)
_BOTH_FORMS = {
    "을": "을(를)", "를": "을(를)", "은": "은(는)", "는": "은(는)", "이": "이(가)", "가": "이(가)",
    "과": "과(와)", "와": "과(와)", "으로": "(으)로", "로": "(으)로",
}  # fmt: skip
_LINE = re.compile(r"^\s*(?:\"([^\"]+)\"|'([^']+)'|([\w.$-]+))\s*[:=]\s*(.*?)\s*;?\s*$")


class UnreadableStrings(Exception):
    """문구 파일의 형식을 읽을 수 없다."""


def load(path: Path) -> dict[str, str]:
    """문구 파일을 {키: 문구}로 읽는다. JSON과 ARB, 안드로이드 XML, 그리고 '키: 값'이나 '키 = 값'을 한 줄씩 적은 파일을 읽는다."""
    try:
        raw = path.read_text(encoding="utf-8-sig")
        if path.suffix in (".json", ".arb"):
            return dict(_flatten(json.loads(raw)))
        if path.suffix == ".xml":
            return dict(_android(ElementTree.fromstring(raw)))
    except (OSError, ValueError, ElementTree.ParseError) as error:
        raise UnreadableStrings(f"{path}을(를) 읽지 못했다: {error}") from error
    found = (_LINE.match(line) for line in raw.splitlines() if not line.lstrip().startswith(("#", "//", "/*")))
    return {hit[1] or hit[2] or hit[3]: hit[4].strip("\"'") for hit in found if hit and hit[4]}


def compare(source: dict[str, str], result: dict[str, str]) -> list[str]:
    """원문 문구와 새 문구를 키마다 대조한다."""
    lines = []
    missing, extra = [key for key in source if key not in result], [key for key in result if key not in source]
    if missing:
        lines.append(f"빠진 키 {len(missing)}개: {', '.join(missing[:15])}")
    if extra:
        lines.append(f"원문에 없는 키 {len(extra)}개: {', '.join(extra[:15])}")
    for key in source.keys() & result.keys():
        before, after = _variables(source[key]), _variables(result[key])
        if before != after:
            gone, added = before - after, after - before
            detail = [f"빠짐 {', '.join(gone)}"] * bool(gone) + [f"생김 {', '.join(added)}"] * bool(added)
            lines.append(f"{key}: 변수나 태그가 원문과 다르다({'; '.join(detail)})")
    same = [key for key in source if result.get(key) == source[key] and re.search(r"[A-Za-z]{3}", source[key])]
    if same:
        lines.append(f"원문 그대로인 문구 {len(same)}개: {', '.join(same[:15])}. 이름처럼 옮기지 않을 것만 남긴다")
    return lines


def inspect(strings: dict[str, str]) -> list[str]:
    """한국어 문구만 보고 알 수 있는 문제."""
    lines = [
        f"{key}: 변수 뒤의 조사 '{hit[1]}'이(가) 받침에 따라 틀릴 수 있다. "
        f"'{_BOTH_FORMS[hit[1]]}'로 쓰거나 조사가 필요 없는 문장으로 고친다"
        for key, value in strings.items()
        for hit in _FIXED_PARTICLE.finditer(value)
    ]
    tones = {key: found for key, value in strings.items() if (found := _tone(value))}
    counted = Counter(tones.values())
    if len(counted) > 1:
        main, _ = counted.most_common(1)[0]
        others = [key for key, found in tones.items() if found != main]
        lines.append(f"말투가 섞였다. {main} {counted[main]}개, 다른 말투 {len(others)}개: {', '.join(others[:15])}")
    return lines


def _tone(value: str) -> str | None:
    """문구의 말투. '~하세요'는 어느 말투와도 어울리므로 세지 않는다."""
    found = [T.tone(sentence.text) for sentence in T.sentences(value)]
    return next((tone for tone in reversed(found) if tone in (T.FORMAL, T.POLITE)), None)


def _variables(value: str) -> Counter[str]:
    return Counter(next(filter(None, groups)) for groups in _VARIABLE.findall(value))


def _flatten(node: object, path: str = "") -> list[tuple[str, str]]:
    if isinstance(node, str):
        return [(path, node)]
    if isinstance(node, dict):
        children = [(str(key), child) for key, child in node.items() if not str(key).startswith("@")]
    elif isinstance(node, list):
        children = [(str(index), child) for index, child in enumerate(node)]
    else:
        return []
    return [pair for key, child in children for pair in _flatten(child, f"{path}.{key}" if path else key)]


def _android(root: ElementTree.Element) -> list[tuple[str, str]]:
    pairs = []
    for node in root:
        name, items = node.get("name", ""), node.findall("item")
        if items:
            pairs += [
                (f"{name}.{item.get('quantity', index)}", "".join(item.itertext())) for index, item in enumerate(items)
            ]
        elif node.tag == "string":
            pairs.append((name, "".join(node.itertext())))
    return pairs
