# korean-writing

Claude Code 가 한국어 글을 AI 티 나지 않게 쓰도록 돕는 skill 과 hook 입니다. 화면 문구, 보고서, 메일, 대화 답에 씁니다.

- **skill** (`skills/korean-writing/SKILL.md`): 한국어 글을 쓰기 전에 Claude 가 읽습니다. 원칙, 글 종류별 모양, 쓰지 않는 표현, 고치는 절차, 고쳐 쓴 예시를 담고 있습니다.
- **hook** (`hooks/korean_writing_check.py`): skill 의 「쓰지 않는 표현」을 기계로 검사합니다.
  - 답을 끝낼 때(Stop): 쓰지 않는 표현이 있거나 답이 거의 영어면 한 번 다시 쓰게 합니다.
  - 글 파일을 저장할 때(PreToolUse): 쓰지 않는 표현을 새로 넣으면 저장을 막습니다. 문맥에 따라 맞을 수 있는 표현은 막지 않고 목록만 보여 줍니다.

## 설치

1. 파일을 복사합니다.
   - `skills/korean-writing/` → `~/.claude/skills/korean-writing/`
   - `hooks/korean_writing_check.py` → `~/.claude/hooks/korean_writing_check.py`
2. `~/.claude/settings.json` 의 `hooks` 에 아래를 더합니다. 경로는 자기 PC 에 맞게 바꿉니다.

```json
{
  "hooks": {
    "Stop": [
      { "hooks": [ { "type": "command", "command": "python -I \"~/.claude/hooks/korean_writing_check.py\"", "timeout": 10 } ] }
    ],
    "PreToolUse": [
      { "matcher": "Edit|Write|MultiEdit",
        "hooks": [ { "type": "command", "command": "python -I \"~/.claude/hooks/korean_writing_check.py\"", "timeout": 10 } ] }
    ]
  }
}
```

3. `~/.claude/CLAUDE.md` 에 한 줄을 더하면 skill 을 더 잘 불러옵니다.

```
사람이 읽을 한국어 글(화면 문구 · 보고서 · 설명서 · 메일 · 브리핑)을 쓰기 전에 korean-writing skill 을 읽는다.
```

Windows 에서 `~` 가 풀리지 않으면 `C:/Users/<이름>/.claude/...` 처럼 전체 경로를 씁니다. Python 3.8 이상이 필요합니다.

## 검사 기록

hook 은 검사한 결과를 `~/.claude/korean-writing-hits.jsonl` 에 한 줄씩 남깁니다. 어떤 표현이 자주 걸리는지 보고 목록을 고칠 때 씁니다. 경로는 환경 변수 `KOREAN_WRITING_LOG` 로 바꿀 수 있습니다.

## 시험

```
python -I tests/test_hook.py
```

13개 경우를 돌리고 마지막 줄에 실패 수를 출력합니다.

## 고칠 때

- skill 의 「쓰지 않는 표현」 표와 hook 의 `BLOCK` 목록은 같아야 합니다. 하나를 고치면 다른 하나도 고칩니다.
- 프로젝트마다 다른 용어와 말투는 이 skill 이 아니라 그 프로젝트의 용어집이나 말투 규칙에 둡니다. skill 은 프로젝트 규칙을 먼저 따르게 되어 있습니다.
