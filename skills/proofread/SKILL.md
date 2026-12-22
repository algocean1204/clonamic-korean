---
name: proofread
description: 문장은 그대로 두고 맞춤법, 띄어쓰기, 조사, 외래어 표기만 바로잡는다. 사용자가 직접 입력할 때만 실행한다.
argument-hint: 볼 글이나 파일
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/skills/clonamic-korean/scripts/kor.py" *)
---

사용자가 아래 글의 맞춤법과 띄어쓰기만 봐 달라고 했다. 파일 이름이면 그 파일을 읽는다. 아무것도 없으면 볼 글을 달라고 한다.

$ARGUMENTS

`clonamic-korean` 스킬을 열고(이 세션에서 이미 열었으면 다시 열지 않는다) 거기 적힌 방법으로 `proofread` 플레이북을 읽은 다음, 그 순서대로 끝까지 한다. 문장을 새로 쓰지 않는다.
