#!/usr/bin/env python3
"""한국어 글을 되읽고 검사하는 명령. 글을 고치지는 않는다. 표준 라이브러리만 쓰고 인터넷에 접속하지 않는다.

  kor.py playbook rewrite               플레이북을 읽는다. 이름을 여럿 적어도 되고, 적지 않으면 목록을 보여 준다
  kor.py read - <<'글'                  초안을 문장마다 번호를 붙여 되돌려받는다. 파일을 만들지 않는다
  kor.py read - --again <<'글'          다시 쓴 글을 한 번 더 읽는다. 이번에는 글 전체를 본다. 작업 보고의 초안에는 --report를 붙인다
  kor.py read 글.md --from 원문.md       고친 글이 원문의 숫자, 이름, 조건을 지켰는지도 함께 본다
  kor.py facts 새글.md 원문.md           원문과 달라진 숫자, 이름, 코드, 링크만 본다. 번역이면 --translated를 붙인다
  kor.py diff 원문.md 새글.md            바뀐 곳만 본다
  kor.py spell 글.md                    틀린 표기, 띄어쓰기, 조사, 외래어 표기를 찾는다
  kor.py count 글.md --limit 500        글자 수와 말로 읽는 시간을 잰다
  kor.py terms 글.md                    한 대상을 여러 가지로 적은 곳을 찾는다
  kor.py split 긴글.md 폴더              절마다 나눈다. 코드 블록은 자리표로 바꾸어 지킨다
  kor.py join 폴더 결과.md               새로 쓴 조각을 붙인다. 빠진 것이 있으면 붙이지 않고 알려 준다
  kor.py strings ko.json --from en.json 화면 문구의 변수, 조사, 말투를 본다
  kor.py subtitle ko.srt --from en.srt  자막의 줄 길이, 읽는 속도, 달라진 시간을 본다
  kor.py voice 글.md …                  글쓴이의 버릇을 잰다. --draft 초안.md를 붙이면 초안과 비교한다
  kor.py card                           말투 카드를 본다. save, remove로 저장하고 지운다
  kor.py words                          정한 말을 본다. add, remove로 넣고 뺀다
  kor.py speed                          되읽기를 얼마나 할지 본다. 끔, 빠르게, 보통, 꼼꼼하게
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # 설치된 폴더에 캐시 파일을 남기지 않는다
sys.path.insert(0, str(Path(__file__).resolve().parent))

from korean import changes, count, facts, parts, playbooks, reread, session, small_model, spelling  # noqa: E402
from korean import strings, subtitles, terms, voice, words  # noqa: E402
from korean import text as T  # noqa: E402

_MOST_SHOWN = 60
_NOT_KOREAN = "한국어 문장이 없다. 초안을 `kor.py read - <<'글'` 뒤에 붙여 넣는다."


class _UsageError(Exception):
    """받은 값으로는 할 수 없는 일이다."""


_TOLD_IN_ONE_LINE = (
    _UsageError,
    T.UnreadableText,
    parts.BrokenParts,
    playbooks.UnknownPlaybook,
    strings.UnreadableStrings,
    subtitles.UnreadableSubtitles,
)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = _parser().parse_args(argv)
    try:
        return args.run(args)
    except _TOLD_IN_ONE_LINE as error:
        print(error, file=sys.stderr)
        return 2


def _playbook(args: argparse.Namespace) -> int:
    if args.names:
        print(playbooks.text(args.names))
    else:
        _list(playbooks.titles(), "")
    return 0


def _read(args: argparse.Namespace) -> int:
    text = _korean(args.text)
    source = T.read(args.source) if args.source else None
    print(reread.report(text, source, again=args.again, work_report=args.report, decided=words.load(Path.cwd())))
    return 0


def _facts(args: argparse.Namespace) -> int:
    found = facts.compare(T.read(args.source), T.read(args.text), translated=args.translated)
    _list(found, "원문과 달라진 숫자, 이름, 코드, 링크가 없다.")
    return 0


def _diff(args: argparse.Namespace) -> int:
    source, result = T.read(args.source), T.read(args.text)
    found = changes.changes(source, result)
    if found:
        print(f"바뀐 곳 {len(found)}곳, 원문 어절의 {100 * changes.changed_share(source, result):.0f}%")
    _list(found, "바뀐 곳이 없다.")
    return 0


def _spell(args: argparse.Namespace) -> int:
    text = _korean(args.text)
    found = spelling.errors(text, loanwords=True)
    _list([f"{text.count(chr(10), 0, mark.start) + 1}줄 {reread.describe(text, mark)}" for mark in found], "확실히 틀린 표기는 없다.")
    if found:
        print("문맥에 따라 갈리는 표기는 여기에 나오지 않는다. 글을 직접 읽으며 찾는다.")
    return 0


def _count(args: argparse.Namespace) -> int:
    _list(count.report(count.measure(T.read(args.text)), args.limit, args.unit), "")
    return 0


def _terms(args: argparse.Namespace) -> int:
    text = "\n\n".join(map(T.read, args.texts))
    decided = [reread.describe(text, mark) for mark in words.broken(text, words.load(Path.cwd()))]
    _list(terms.variants(text) + decided, "표기가 갈린 말이 없다.")
    return 0


def _split(args: argparse.Namespace) -> int:
    pieces = parts.split(T.read(args.text), Path(args.folder), args.size)
    for piece in pieces:
        print(f"{piece.source} ({len(piece.text):,}자) {piece.title}")
    print(f"조각마다 새로 쓴 글을 같은 번호의 {pieces[0].result.name} 꼴로 저장한다. ⟦코드 1⟧ 같은 자리표는 그대로 둔다.")
    return 0


def _join(args: argparse.Namespace) -> int:
    text = parts.join(Path(args.folder))
    Path(args.result).write_text(text, encoding="utf-8")
    print(f"{args.result}에 {len(text):,}자를 저장했다. 조각이 이어지는 곳과 용어(`kor.py terms`)를 확인한다.")
    return 0


def _strings(args: argparse.Namespace) -> int:
    result = strings.load(Path(args.file))
    found = strings.compare(strings.load(Path(args.source)), result) if args.source else []
    _list(found + strings.inspect(result), f"문구 {len(result)}개에서 고칠 곳을 찾지 못했다.")
    return 0


def _subtitle(args: argparse.Namespace) -> int:
    result = subtitles.parse(T.read(args.file))
    found = subtitles.compare(subtitles.parse(T.read(args.source)), result) if args.source else []
    found += subtitles.inspect(result, args.line, args.speed)
    _list(found[:_MOST_SHOWN], f"자막 {len(result)}개에서 고칠 곳을 찾지 못했다.")
    if len(found) > _MOST_SHOWN:
        print(f"이 밖에 {len(found) - _MOST_SHOWN}곳이 더 있다. 위의 곳을 고치고 다시 실행한다.")
    return 0


def _voice(args: argparse.Namespace) -> int:
    owner = voice.measure(list(map(T.read, args.texts)))
    if owner is None:
        raise _UsageError(_NOT_KOREAN)
    if args.draft:
        draft = voice.measure([_korean(args.draft)])
        _list(voice.compare(owner, draft), "평소 말투와 눈에 띄게 다른 점이 없다.")
    else:
        _list(voice.report(owner), "")
    return 0


def _card(args: argparse.Namespace) -> int:
    path = voice.card_file()
    if args.action == "save":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_korean(args.text), encoding="utf-8")
        print(f"{path}에 저장했다. 다음 세션부터 저절로 적용된다.")
    elif args.action == "remove":
        path.unlink(missing_ok=True)
        print("말투 카드를 지웠다.")
    else:
        print(T.read(str(path)) if path.is_file() else "말투 카드가 없다.")
    return 0


def _words(args: argparse.Namespace) -> int:
    here = Path.cwd()
    if args.action == "add":
        if not args.word:
            raise _UsageError('쓸 말을 적는다: kor.py words add "구조" --not "모양" --note "IT 글에서"')
        avoid = [word.strip() for word in (args.avoid or "").split(",") if word.strip()]
        print(f"{words.add(args.word, avoid, args.note or '', project=here if args.project else None)}에 적었다.")
    elif args.action == "remove":
        if not args.word:
            raise _UsageError('지울 말을 적는다: kor.py words remove "구조"')
        changed = words.remove(args.word, here)
        print(f"{', '.join(map(str, changed))}에서 지웠다." if changed else f"'{args.word}'을(를) 찾지 못했다.")
    else:
        _list([f"[{word.scope}] {word.sentence()}" for word in words.load(here)], "정한 말이 없다.")
    return 0


def _speed(args: argparse.Namespace) -> int:
    if args.name:
        session.set_speed(args.name)
    print(f"되읽기 속도: {session.speed()}")
    _list([f"{name}: {meaning}" for name, meaning in session.SPEEDS.items()], "")
    if args.name:
        print("다음 세션부터 저절로 적용된다. 이번 세션에서도 이대로 한다.")
    return 0


def _session(_: argparse.Namespace) -> int:
    sys.stdout.write(session.opening(Path.cwd()))
    return 0


def _after_tool(_: argparse.Namespace) -> int:
    answer = small_model.next_step(json.load(sys.stdin))
    if answer:
        print(json.dumps(answer, ensure_ascii=False))
    return 0


def _korean(path: str) -> str:
    text = T.read(path)
    if not T.sentences(text):
        raise _UsageError(_NOT_KOREAN)
    return text


def _list(lines: list[str], nothing: str) -> None:
    print("\n".join("- " + line for line in lines) if lines else nothing)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kor.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(metavar="명령", required=True)

    def command(name: str, run) -> argparse.ArgumentParser:
        added = commands.add_parser(name)
        added.set_defaults(run=run)
        return added

    command("playbook", _playbook).add_argument("names", nargs="*", help="플레이북 이름")

    read = command("read", _read)
    read.add_argument("text", nargs="?", default="-", help="글 파일. '-'이면 표준 입력")
    read.add_argument("--again", action="store_true", help="글 전체를 보는 두 번째 되읽기")
    read.add_argument("--report", action="store_true", help="작업 보고의 초안. 편집자 대신 두 번째 되읽기로 이어진다")
    read.add_argument("--from", dest="source", help="고치기 전의 원문")

    facts_ = command("facts", _facts)
    facts_.add_argument("text", help="새로 쓴 글")
    facts_.add_argument("source", help="원문")
    facts_.add_argument("--translated", action="store_true", help="원문이 외국어이면 숫자, 코드, 링크만 비교한다")

    diff = command("diff", _diff)
    diff.add_argument("source", help="원문")
    diff.add_argument("text", help="새로 쓴 글")

    command("spell", _spell).add_argument("text", nargs="?", default="-")

    count_ = command("count", _count)
    count_.add_argument("text", nargs="?", default="-")
    count_.add_argument("--limit", type=int, help="글자 수 제한")
    count_.add_argument("--unit", choices=("공백 포함", "공백 제외", "바이트"), default="공백 포함", help="제한을 세는 방법")

    command("terms", _terms).add_argument("texts", nargs="+")

    split = command("split", _split)
    split.add_argument("text")
    split.add_argument("folder", help="조각을 둘 새 폴더")
    split.add_argument("--size", type=int, default=parts.DEFAULT_SIZE, help="조각 하나의 글자 수")

    join = command("join", _join)
    join.add_argument("folder")
    join.add_argument("result", help="붙인 글을 저장할 파일")

    strings_ = command("strings", _strings)
    strings_.add_argument("file", help="한국어 문구 파일")
    strings_.add_argument("--from", dest="source", help="원문 문구 파일")

    subtitle = command("subtitle", _subtitle)
    subtitle.add_argument("file", help="한국어 자막 파일(SRT, VTT)")
    subtitle.add_argument("--from", dest="source", help="원문 자막 파일")
    subtitle.add_argument("--line", type=float, default=subtitles.LINE_WIDTH, help="한 줄 글자 수")
    subtitle.add_argument("--speed", type=float, default=subtitles.READING_SPEED, help="1초에 읽는 글자 수")

    voice_ = command("voice", _voice)
    voice_.add_argument("texts", nargs="+", help="글쓴이가 쓴 글")
    voice_.add_argument("--draft", help="말투를 비교할 초안")

    card = command("card", _card)
    card.add_argument("action", nargs="?", choices=("show", "save", "remove"), default="show")
    card.add_argument("text", nargs="?", default="-", help="저장할 카드 파일. '-'이면 표준 입력")

    words_ = command("words", _words)
    words_.add_argument("action", nargs="?", choices=("list", "add", "remove"), default="list")
    words_.add_argument("word", nargs="?", help="쓸 말")
    words_.add_argument("--not", dest="avoid", help="쓰지 않을 말. 여럿이면 쉼표로 나눈다")
    words_.add_argument("--note", help="언제 이렇게 쓰는지")
    words_.add_argument("--project", action="store_true", help="이 프로젝트에만 적용한다")

    command("speed", _speed).add_argument("name", nargs="?", choices=tuple(session.SPEEDS))
    command("session", _session)  # 이 둘은 hooks/에 적힌 훅이 부른다
    command("after-tool", _after_tool)
    return parser


if __name__ == "__main__":
    sys.exit(main())
