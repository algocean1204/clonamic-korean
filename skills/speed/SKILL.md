---
name: speed
description: 한국어 글을 내기 전에 되읽기를 얼마나 할지 정한다. 끔, 빠르게, 보통, 꼼꼼하게 가운데 하나를 붙인다. 사용자가 직접 입력할 때만 실행한다.
argument-hint: 끔 | 빠르게 | 보통 | 꼼꼼하게
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/../clonamic-korean/scripts/kor.py" *)
---

사용자가 되읽기 속도를 보거나 바꾸려고 이 명령을 직접 입력했다.

입력한 말: $ARGUMENTS

1. 입력한 말이 없으면 `python3 "${CLAUDE_SKILL_DIR}/../clonamic-korean/scripts/kor.py" speed`를 실행한다. 있으면 뜻이 맞는 것을 `끔`, `빠르게`, `보통`, `꼼꼼하게`에서 골라 끝에 붙여 실행한다. 어느 것인지 알 수 없으면 실행하지 않고 네 가지를 알려 준다.
2. 지금 설정이 무엇인지 한두 문장으로 알려 준다. 바꾸었으면 이번 세션에서도 바로 그대로 한다.
