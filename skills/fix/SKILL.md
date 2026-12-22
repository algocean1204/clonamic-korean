---
name: fix
description: 붙여 넣은 글이나 파일을 한국 사람이 쓴 것처럼 고친다. 사용자가 직접 입력할 때만 실행한다.
argument-hint: 고칠 글이나 파일
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/skills/clonamic-korean/scripts/kor.py" *)
---

사용자가 아래 글을 자연스러운 한국어로 고쳐 달라고 했다. 파일 이름이면 그 파일을 읽는다. 아무것도 없으면 이 대화에서 가장 최근에 나온 한국어 글을 고친다. 그것도 없으면 고칠 글을 달라고 한다.

$ARGUMENTS

`clonamic-korean` 스킬을 열고(이 세션에서 이미 열었으면 다시 열지 않는다) 거기 적힌 방법으로 `rewrite` 플레이북을 읽은 다음, 그 순서대로 끝까지 한다. 4,000자가 넘으면 `long`도 함께 읽는다.
