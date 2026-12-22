---
name: translate
description: 외국어 글이나 파일을 처음부터 한국어로 쓴 글처럼 번역한다. 사용자가 직접 입력할 때만 실행한다.
argument-hint: 번역할 글이나 파일
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/skills/clonamic-korean/scripts/kor.py" *)
---

사용자가 아래 글을 한국어로 번역해 달라고 했다. 파일 이름이나 주소면 그 글을 읽는다. 아무것도 없으면 번역할 글을 달라고 한다.

$ARGUMENTS

`clonamic-korean` 스킬을 열고(이 세션에서 이미 열었으면 다시 열지 않는다) 거기 적힌 방법으로 `translate` 플레이북을 읽은 다음, 그 순서대로 끝까지 한다. `en.json` 같은 화면 문구 파일이면 `ui`를 따르고, 4,000자가 넘으면 `long`도 함께 읽는다.
