# doc-skills

AI 에이전트가 문서를 다루는 방식을 바로잡는 skill 두 개.

| skill | 무엇을 하나 |
|---|---|
| `doc-curator` | 문서를 쓰거나 정리할 때 읽는다. 코드나 데이터를 보면 알 수 있는 것은 쓰지 않고, 이유 · 버린 대안 · 제약처럼 원본으로 알 수 없는 것만 남긴다. 문서 종류마다 양식이 있다(ADR · PRD · FRD · 용어집 · backlog · 보고서 등). |
| `domain-interviewer` | 현업 담당자에게 파일 하나를 보내면, 담당자가 쓰는 AI 가 인터뷰어가 되어 업무 흐름과 불편한 곳을 담당자의 말로 받아 적는다. 말하지 않은 것은 지어내지 않고 빈칸으로 둔다. |

## 왜 만들었나

에이전트는 작업할 때마다 문서를 만든다. 코드에 이미 있는 내용을 옮겨 적고, 계획서와 요약 파일을 저장소에 남기고, 문서에 바뀐 경과를 적는다. 이런 문서는 코드가 바뀌면 틀린 문서가 되고, 다음에 읽는 에이전트는 그 문서를 믿고 일한다. `doc-curator` 는 문서의 수와 내용을 줄이는 규칙이다.

`domain-interviewer` 는 요구 사항을 들을 때 에이전트가 빈 곳을 그럴듯하게 채우고, 문제를 다 듣기 전에 해결책부터 말하는 것을 막는다.

## 설치

Claude Code 에서는 skill 폴더를 skills 폴더에 복사한다.

```bash
git clone https://github.com/youandh01/doc-skills
```

```bash
cp -r doc-skills/doc-curator doc-skills/domain-interviewer ~/.claude/skills/
```

한 프로젝트에서만 쓰려면 그 프로젝트의 `.claude/skills/` 에 복사한다.

## 쓰는 법

- **doc-curator**: "문서로 남기자", "ADR 작성", "문서 정리" 같은 요청에 에이전트가 스스로 읽는다. 양식은 `doc-curator/assets/templates/` 에 있다.
- **domain-interviewer**: `domain-interviewer/domain-storytelling-interviewer.md` 파일 하나를 담당자에게 보낸다. 담당자가 그 파일을 평소 쓰는 AI 에 넣으면 인터뷰가 시작된다. 함께 보낼 안내문은 `전문가에게-보내는-안내.md` 에 있다. 이 파일은 Claude Code 가 아닌 다른 AI 에서도 쓸 수 있다.

`domain-interviewer/samples/` 의 문서는 가짜 담당자로 시험한 결과다. 실제 회사가 아니다.

## 라이선스

MIT. [LICENSE](LICENSE) 참고.
