# claude-guardrails

Claude Code 에이전트가 지킬 규칙과, 글 · 문서를 다루는 skill 을 모은 레포입니다. 한 달 동안 세션을 회고하며 같은 지시를 되풀이한 것을 골라, 지침 문서로 적거나 hook 으로 강제했습니다. 어느 프로젝트에서나 씁니다.

## 들어 있는 것
- `rules/agent-rules.md`: 전역 지침 7줄. 주장에 근거 표시(measured · inferred · guess)를 붙이고, 확인 결과를 VERIFIED · NOT VERIFIED · INCONCLUSIVE 로 말하고, 파일을 고친 턴은 답의 끝에 「남은 일」을 이유와 함께 적게 합니다. 요청받은 일은 미루지 않고 끝내고, 찾은 큰 문제는 지금 할지 나중에 할지 버릴지 매번 묻게 합니다.
- `skills/korean-writing/SKILL.md`: 한국어 글을 AI 티 나지 않게 쓰는 skill. 원칙, 글 종류별 모양, 쓰지 않는 표현, 고치는 절차, 고쳐 쓴 예시를 담습니다.
- `skills/doc-curator/`: 문서를 쓰거나 정리할 때 읽는 skill. 코드나 데이터를 보면 알 수 있는 것은 쓰지 않고, 이유 · 버린 대안 · 제약처럼 원본으로 알 수 없는 것만 남깁니다. 문서 종류마다 양식이 `assets/templates/` 에 있습니다(ADR · PRD · FRD · 용어집 · backlog · 보고서 등).
  - 에이전트는 작업할 때마다 코드에 이미 있는 내용을 옮겨 적고, 계획서를 저장소에 남기고, 바뀐 경과를 문서에 적습니다. 이런 문서는 코드가 바뀌면 틀린 문서가 되고, 다음 에이전트가 그 문서를 믿고 일합니다. 그래서 문서의 수와 내용을 줄이는 규칙을 둡니다.
- `skills/domain-interviewer/`: 현업 담당자에게 파일 하나를 보내면, 담당자가 쓰는 AI 가 인터뷰어가 되어 업무 흐름과 불편한 곳을 담당자의 말로 받아 적습니다. 말하지 않은 것은 지어내지 않고 빈칸으로 둡니다.
  - 담당자에게 보낼 파일은 `domain-storytelling-interviewer.md`, 함께 보낼 안내문은 `전문가에게-보내는-안내.md` 입니다. Claude Code 가 아닌 다른 AI 에서도 씁니다.
  - `samples/` 의 문서는 가짜 담당자로 시험한 결과입니다. 실제 회사가 아닙니다.
- `skills/git-flow/`: 이슈를 만들고, develop 에서 연 worktree 로 일하고, PR 로만 합치는 skill. PR 마다 서브에이전트가 리뷰하고 머지는 사용자의 승인 뒤에만 합니다. 여러 에이전트가 한 저장소에서 동시에 일할 때 서로의 작업을 막지 않게 하는 규칙도 담습니다. `hooks/` 의 두 파일은 main 과 develop 에 직접 commit 하거나 push 하는 것을 막고, 저장소마다 복사해 씁니다.
- `hooks/korean_writing_check.py`: `rules/agent-rules.md` 와 korean-writing 의 일부를 기계로 검사하는 hook.
  - 답을 끝낼 때(Stop): 쓰지 않는 표현이 있거나 답이 거의 영어면 한 번 다시 쓰게 합니다. 파일을 고치거나 commit 한 턴인데 「남은 일:」 줄이 없어도 다시 쓰게 합니다. 「남은 일」의 항목에 이유(사용자 결정 · 대기 · 나중에 · 실행 중)가 없으면 그 일을 끝내거나 이유를 붙이게 합니다. 이유가 사실인지는 보지 못합니다. 항목에 뜻풀이 없는 번호가 있거나, 여러 일을 한 줄에 이어 적었거나, 사용자가 무엇 가운데 고르는지 없으면 풀어 쓰게 합니다.
  - 글 파일을 저장할 때(PreToolUse): 쓰지 않는 표현을 새로 넣으면 저장을 막습니다. 문맥에 따라 맞을 수 있는 표현은 막지 않고 목록만 보여 줍니다.

## 설치
레포를 원본으로 두고 `~/.claude` 가 레포를 읽게 잇습니다. 레포를 고치면 바로 반영됩니다. Python 3.8 이상이 필요합니다.

1. 레포를 받습니다.
   ```
   git clone https://github.com/youandh01/claude-guardrails.git
   ```
2. skill 폴더(`korean-writing` · `doc-curator` · `domain-interviewer` · `git-flow`)를 하나씩 잇습니다. 아래는 `korean-writing` 의 예입니다.
   - Windows(관리자 권한 없이 됨): `cmd /c mklink /J "%USERPROFILE%\.claude\skills\korean-writing" "<레포>\skills\korean-writing"`
   - macOS · Linux: `ln -s <레포>/skills/korean-writing ~/.claude/skills/korean-writing`
3. `~/.claude/CLAUDE.md` 에 지침을 불러오는 줄을 더합니다.
   ```
   @<레포>/rules/agent-rules.md
   ```
4. `~/.claude/settings.json` 의 `hooks` 에 아래를 더합니다. `<레포>` 는 전체 경로로 씁니다(Windows 는 `C:/Users/<이름>/...`).
   ```json
   {
     "hooks": {
       "Stop": [
         { "hooks": [ { "type": "command", "command": "python -I \"<레포>/hooks/korean_writing_check.py\"", "timeout": 10 } ] }
       ],
       "PreToolUse": [
         { "matcher": "Edit|Write|MultiEdit",
           "hooks": [ { "type": "command", "command": "python -I \"<레포>/hooks/korean_writing_check.py\"", "timeout": 10 } ] }
       ],
       "PostToolUse": [
         { "matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell",
           "hooks": [ { "type": "command", "command": "python -I \"<레포>/hooks/korean_writing_check.py\"", "timeout": 10 } ] }
       ]
     }
   }
   ```

## 검사 기록
hook 은 걸린 표현을 `~/.claude/korean-writing-hits.jsonl` 에 한 줄씩 남깁니다. `matches` 칸에는 걸린 낱말이 앞뒤 20자와 함께 남습니다. 자주 걸리는 표현과 잘못 걸린 경고를 보고 목록을 고칠 때 씁니다. 경로는 `settings.json` 의 `env` 에 `KOREAN_WRITING_LOG` 를 두어 바꿉니다.

## 시험
```
python -I tests/test_hook.py
```
47개 경우를 실행하고, 기록에 걸린 낱말이 남는지 확인한 뒤, 마지막 줄에 실패 수를 출력합니다.

## 고칠 때
- skill 의 「쓰지 않는 표현」 표와 hook 의 `BLOCK` 목록은 같아야 합니다. 하나를 고치면 다른 하나도 고칩니다.
- 「남은 일」 형식을 바꾸면 `rules/agent-rules.md`, skill 의 「브리핑 · 보고의 모양」, hook 의 `REMAINING` · `REASONS` 를 함께 고칩니다.
- 한 프로젝트에만 맞는 용어 · 말투 · 작업 규칙은 여기 두지 않고 그 프로젝트의 CLAUDE.md 나 용어집에 둡니다.
- 문장을 어떻게 쓰나(낱말 · 비유 · 서식)는 korean-writing 에만 둡니다. doc-curator 는 문서에 무엇을 남기나만 정하고, 문장은 korean-writing 을 가리킵니다.

## 라이선스
MIT. [LICENSE](LICENSE) 참고.
