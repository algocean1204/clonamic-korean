# 번역하기

외국어 글을 한국어로 옮긴다. 잘된 번역은 원문을 옆에 두지 않아도 읽히고, 처음부터 한국어로 쓴 글처럼 보인다. **문장을 옮기지 않고 뜻을 옮긴다.**

## 순서

1. **누가 어디에서 읽을 번역인지 정한다.** 개발 문서인지, 기사인지, 메일인지에 따라 말투가 달라진다. 같은 저장소나 사이트에 먼저 번역해 둔 글이 있으면 그 글의 말투와 용어를 따른다. 사용자가 말투를 정하지 않았으면 개발 문서와 안내는 합니다체, 기사와 칼럼은 한다체로 쓴다.
2. **용어를 먼저 정한다.** 원문을 끝까지 읽으며 자주 나오는 용어를 고르고, 용어마다 한국어로 어떻게 적을지 하나로 정한다. 사용자가 정한 말이 있으면 그것을 따른다.
   - 현장에서 외래어로 부르면 외래어로 쓴다: cache → 캐시, callback → 콜백, deployment → 배포
   - 굳은 번역어가 있으면 번역어로 쓴다: environment variable → 환경 변수, deprecated → 지원 중단 예정
   - 제품 이름, 코드, 명령은 원어로 둔다: GitHub, `npm install`
   - 굳은 말이 없으면 뜻이 통하는 말로 쓰고, 처음 나올 때만 괄호에 원어를 적는다: 전체 화면 대체(full-page fallback)
3. **한 문단씩 새로 쓴다.** 문단을 읽고 '이 문단이 독자에게 하려는 말이 무엇인가'를 파악한 다음, 원문을 보지 않고 한국어로 쓴다. 문장 수와 순서는 원문과 달라도 된다. 잘 풀리지 않는 영어 표현이 나오면 `kor.py playbook english`에서 찾아본다.
4. **되읽는다.** `kor.py read -`에 넣고 다시 쓴다.
5. **편집자에게 한 번 맡긴다.** <요청>과 <초안>만 넘긴다. 원문은 넘기지 않는다.
6. **대조자에게 맡긴다.** <요청>, 외국어 <원문>, 편집자가 돌려준 <새 글>을 넘긴다.
7. **저장하고 확인한다.** `kor.py facts 번역.md 원문.md --translated`로 숫자와 코드와 링크를 확인하고, 용어가 여러 번 나오는 글이면 `kor.py terms 번역.md`로 표기가 갈린 곳을 찾는다. 어긋난 곳만 바로잡는다.
8. 번역문을 낸다. 뜻을 확신할 수 없는 곳이나 일부러 다르게 옮긴 곳이 있으면 번역문과 떼어서 알려 준다.

4,000자가 넘으면 `long` 플레이북을 함께 따른다.

## 영어를 옮길 때

- **주어가 사물인 문장은 사람이나 상황을 중심으로 바꾼다.** This guide shows you how to → 이 문서에서는 ~하는 방법을 설명합니다. The new version lets users → 새 버전에서는 ~할 수 있습니다.
- **대명사는 빼거나 이름으로 바꾼다.** you는 거의 옮기지 않는다. it, they, this는 무엇을 가리키는지 분명하면 빼고, 헷갈리면 이름을 다시 쓴다. '그것', '그들', '당신'은 쓰지 않는다.
- **긴 꾸밈말은 문장을 나눈다.** a tool that helps teams that work remotely share files → 원격으로 일하는 팀이 파일을 공유할 때 쓰는 도구. 관계절이 길면 앞뒤 두 문장으로 나누고 '-는데, -아서'로 잇는다.
- **by ~ing, through, with는 '~해서, ~하면'으로 푼다.** By caching the result, you can → 결과를 캐싱해 두면 ~할 수 있습니다.
- **수동태는 누가 하는지 드러나게 바꾼다.** The file is created when → ~하면 파일이 생성됩니다. 사람이 하는 일이면 능동으로: Requests are reviewed by → ~가 요청을 검토합니다.
- **복수의 '-들'과 '하나의'는 대개 뺀다.** 셀 필요가 있을 때만 남긴다.
- **시간과 조건은 문장 앞에 둔다.** 영어에서 뒤에 붙는 if, when, unless, before는 앞으로 옮긴다.
- **줄표와 쌍반점, 문장 안의 쌍점은 쓰지 않는다.** '-는데', '즉', 마침표로 바꾼다.
- **부정으로 물은 말에 하는 yes와 no는 반대로 옮긴다.** 영어는 사실에 맞추고 한국어는 묻는 말에 맞춘다. "You haven't paid yet?" "No." → '아직 결제 안 하셨어요?' '네.'
- **비유와 관용구는 뜻만 옮긴다.** 원문의 농담을 살릴 수 없으면 뺀다. 우리말 속담으로 억지로 바꾸지 않는다.

## 본보기

모두 새로 지은 글이다.

### 1. 개발 문서 (합니다체)

원문
> By default, the client retries failed requests up to three times with exponential backoff. This helps your application stay resilient when the network is flaky, but it also means that a single call can take much longer than you expect. If you're calling the API from a user-facing page, consider lowering `maxRetries` so that users aren't left waiting.

문장을 그대로 옮긴 글
> 기본적으로, 클라이언트는 지수 백오프와 함께 실패한 요청을 최대 세 번까지 재시도합니다. 이는 네트워크가 불안정할 때 당신의 애플리케이션이 탄력적으로 유지되도록 돕지만, 단일 호출이 예상보다 훨씬 더 오래 걸릴 수 있음을 의미하기도 합니다. 만약 사용자 대면 페이지에서 API를 호출하고 있다면, 사용자들이 기다리게 되지 않도록 `maxRetries`를 낮추는 것을 고려하세요.

뜻을 옮긴 글
> 요청이 실패하면 클라이언트는 기본적으로 최대 세 번까지 재시도하며, 재시도 간격은 지수 백오프 방식으로 늘어납니다. 덕분에 네트워크가 불안정해도 애플리케이션이 쉽게 멈추지 않지만, 호출 한 번이 예상보다 훨씬 오래 걸릴 수도 있습니다. 사용자가 보는 화면에서 API를 호출한다면 `maxRetries` 값을 낮춰서 사용자가 오래 기다리지 않게 하는 것이 좋습니다.

### 2. 읽을거리 (한다체)

원문
> Most people assume that sleep is something the brain does passively. It isn't. While you rest, your brain is busy sorting the day's memories, deciding what to keep and what to let go. Skip a night, and that work simply doesn't get done.

문장을 그대로 옮긴 글
> 대부분의 사람들은 수면이 뇌가 수동적으로 하는 것이라고 가정한다. 그렇지 않다. 당신이 쉬는 동안, 당신의 뇌는 그날의 기억들을 분류하며 무엇을 간직하고 무엇을 놓아줄지를 결정하느라 바쁘다. 하룻밤을 건너뛰면, 그 작업은 단순히 완료되지 않는다.

뜻을 옮긴 글
> 흔히 잠을 자는 동안에는 뇌도 함께 쉰다고 생각하지만 사실은 그렇지 않다. 뇌는 자는 동안에도 그날의 기억을 정리하면서 무엇을 남기고 무엇을 지울지 가려낸다. 하룻밤을 새우면 이 작업을 통째로 거르는 셈이다.

### 3. 메일 (합니다체)

원문
> Just a quick heads-up that we'll be migrating the staging server this Thursday. You may see some downtime between 2 and 4 p.m. Please hold off on any deployments until you hear back from me. Happy to answer any questions!

뜻을 옮긴 글
> 이번 주 목요일에 스테이징 서버를 이전할 예정이라 미리 알려 드립니다. 오후 2시부터 4시 사이에 접속이 잠시 끊길 수 있습니다. 이전이 끝나면 제가 다시 연락드릴 테니 그때까지는 배포를 미뤄 주세요. 궁금한 점은 저에게 물어보시면 됩니다.
