# claude-guardrails

Claude Code 에이전트가 지킬 규칙을 모은 레포입니다. 한 달 동안 세션을 회고하며 같은 지시를 되풀이한 것을 골라, 지침 문서로 적거나 hook 으로 강제했습니다. 어느 프로젝트에서나 씁니다.

## 들어 있는 것
- `rules/agent-rules.md`: 전역 지침 5줄. 주장에 근거 표시(measured · inferred · guess)를 붙이고, 확인 결과를 VERIFIED · NOT VERIFIED · INCONCLUSIVE 로 말하고, 파일을 고친 턴은 「남은 일: …」 한 줄로 끝내게 합니다.
- `skills/korean-writing/SKILL.md`: 한국어 글을 AI 티 나지 않게 쓰는 skill. 원칙, 글 종류별 모양, 쓰지 않는 표현, 고치는 절차, 고쳐 쓴 예시를 담습니다.
- `hooks/korean_writing_check.py`: 위 두 문서의 일부를 기계로 검사하는 hook.
  - 답을 끝낼 때(Stop): 쓰지 않는 표현이 있거나 답이 거의 영어면 한 번 다시 쓰게 합니다. 파일을 고치거나 commit 한 턴인데 「남은 일:」 줄이 없어도 다시 쓰게 합니다.
  - 글 파일을 저장할 때(PreToolUse): 쓰지 않는 표현을 새로 넣으면 저장을 막습니다. 문맥에 따라 맞을 수 있는 표현은 막지 않고 목록만 보여 줍니다.

## 설치
레포를 원본으로 두고 `~/.claude` 가 레포를 읽게 잇습니다. 레포를 고치면 바로 반영됩니다. Python 3.8 이상이 필요합니다.

1. 레포를 받습니다.
   ```
   git clone https://github.com/youandh01/claude-guardrails.git
   ```
2. skill 폴더를 잇습니다.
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
       ]
     }
   }
   ```

## 검사 기록
hook 은 걸린 표현을 `~/.claude/korean-writing-hits.jsonl` 에 한 줄씩 남깁니다. 자주 걸리는 표현을 보고 목록을 고칠 때 씁니다. 경로는 `settings.json` 의 `env` 에 `KOREAN_WRITING_LOG` 를 두어 바꿉니다.

## 시험
```
python -I tests/test_hook.py
```
17개 경우를 실행하고 마지막 줄에 실패 수를 출력합니다.

## 고칠 때
- skill 의 「쓰지 않는 표현」 표와 hook 의 `BLOCK` 목록은 같아야 합니다. 하나를 고치면 다른 하나도 고칩니다.
- 「남은 일」 형식을 바꾸면 `rules/agent-rules.md`, skill 의 「브리핑 · 보고의 모양」, hook 의 `REMAINING` 을 함께 고칩니다.
- 한 프로젝트에만 맞는 용어 · 말투 · 작업 규칙은 여기 두지 않고 그 프로젝트의 CLAUDE.md 나 용어집에 둡니다.
