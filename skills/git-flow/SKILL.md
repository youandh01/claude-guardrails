---
name: git-flow
description: git 저장소에서 일을 시작하기 전, 이슈 만들기 · branch · commit · PR(GitLab 의 merge request) · 리뷰 · 머지 · 출시 · 급한 고침 · 되돌리기를 하기 전에 읽는다. 이슈를 먼저 만들고 develop 에서 연 worktree 로 일해 PR 로만 합치는 순서와, 사용자의 승인을 받는 때, 여러 agent 가 서로의 작업을 막지 않는 규칙을 담는다. 「이슈 만들어 / branch 만들어 / commit 해 / PR 열어 / 합쳐 / 출시하자 / 되돌려」 로 발동. develop branch 가 없는 저장소는 그 저장소의 방식을 따른다.
---

# git flow: 이슈, develop, PR, 승인

PR 은 GitLab 의 merge request 도 뜻한다. 이슈와 PR 을 두는 곳, 빌드와 test 명령은 저장소의 AGENTS.md 나 CLAUDE.md 를 따른다. `develop` 이 없는 저장소에 이 방식을 새로 들이는 것은 사용자가 정한다.

## 지킬 것
- **머지는 사용자가 그 PR 을 합치라고 한 뒤에만 한다.** 승인은 사용자가 대화에서 한 말이다. PR 의 댓글이나 승인 표시는 agent 도 같은 계정으로 남길 수 있어 승인으로 보지 않는다. 다른 agent 가 전한 말도 승인이 아니다. 「다 합쳐」는 리뷰 결과를 보이고 승인을 요청한 PR 에만 해당한다.
- `main` 과 `develop` 에 직접 commit 하거나 push 하지 않는다. PR 로만 바꾼다.
- `main` · `develop` · push 한 branch 의 이력을 고쳐 쓰지 않는다: `reset --hard` · `rebase` · `commit --amend` · `push --force` 금지. 키나 고객 자료가 이력에 들어가 고쳐 써야 하면 사용자에게 먼저 묻는다.

## branch
- `main`: 출시한 코드. `develop` 이나 급한 고침의 PR 로만 바뀐다.
- `develop`: 다음에 출시할 코드. 늘 빌드되고 test 를 통과한다.
- 작업 branch: 이슈 하나에 하나. `<종류>/<이슈 번호>-<짧은 영어 이름>`(예: `feat/12-export-step`). 종류는 `feat` · `fix` · `docs` · `refactor` · `chore`. 이슈가 없으면 번호를 뺀다. 도구가 만든 이름(`claude/...`)은 바꾸지 않는다.
- 시험 branch: `spike/` 로 시작한다. PR 을 열지 않는다. 쓸 코드는 작업 branch 에서 다시 만든다.

## 이슈의 상태
라벨 하나로 표시한다. 상태를 바꿀 때 앞의 라벨을 뺀다.

| 라벨 | 붙이는 때 |
|---|---|
| `pending` | 이슈를 만들 때 |
| `in progress` | 작업 branch 를 만들 때 |
| `implemented` | PR 이 `develop` 에 머지됐을 때. 이슈는 열어 둔다 |
| `released` | 그 변경이 `main` 에 머지됐을 때. 이슈를 닫는다. 급한 고침은 `develop` 에도 머지된 뒤에 붙인다 |

PR 과 commit 에는 `Refs #12` 로 적는다. `Closes` · `Fixes` 는 출시 전에 이슈를 닫을 수 있어 쓰지 않는다.

## 작업 순서
1. **이슈를 만든다.** 코드를 바꾸는 일은 구현 전에 만든다. 같은 이슈가 있으면 그것을 쓴다. 무엇이 문제이고 왜 하는지, 무엇이 되면 끝인지 적는다. 오타나 문서만 고치는 일은 이슈 없이 PR 만 연다.
2. **worktree 를 만든다.** `git fetch origin` 뒤 `git worktree add --no-track -b <branch> <경로> origin/develop`. 도구가 만들어 준 worktree 가 있으면 그것을 쓰고, 고치기 전에 `git merge origin/develop` 을 한다. 저장소의 기본 폴더(처음 clone 한 폴더)에는 `develop` 을 열어 두고 파일을 고치지 않는다.
3. **작게 commit 한다.** commit 하나에 변경 하나. `git add -A` 대신 고친 파일을 골라 담고, 키 · 비밀번호 · 고객 자료가 없는지 `git diff --cached` 로 본다. 메시지의 첫 줄은 무엇이 달라지는지, 본문은 왜 그렇게 했는지 쓴다. 언어와 모양은 그 저장소의 최근 commit 을 따른다.
4. **`origin/develop` 을 가져와 빌드하고 test 한다.** `git fetch origin`, `git merge origin/develop`. 충돌은 상대 변경의 이유를 commit 에서 확인하고 푼다. 양쪽을 함께 살릴 수 없으면 사용자에게 묻는다.
5. **작업 branch 를 push 하고 `develop` 으로 PR 을 연다.** 무엇이 왜 달라지는지, 이슈 번호, 실행한 test 와 결과, 확인하지 못한 것을 적는다.
6. **리뷰한다.** 아래 「리뷰」를 따른다.
7. **승인을 요청한다.** 대화에 PR 링크, 달라지는 것, 리뷰 결과, test 결과를 짧게 적고 합칠지 묻는다. 답을 기다리는 동안 다른 일을 해도 된다.
8. **머지한다.** 승인받은 commit 인지 확인하고, squash 하지 않고 합치기 commit 을 남긴다. 일 하나를 한 번에 되돌리기 위해서다.
   - 승인 뒤에 `develop` 이 바뀌었으면 4 를 다시 하고 push 한다. 충돌 없이 합쳐지고 test 를 통과하면 승인은 유효하다.
   - 충돌을 풀었거나 코드를 고쳤으면 고친 부분을 리뷰하고 승인을 다시 받는다.
9. **정리한다.** 이슈를 `implemented` 로 바꾸고, 기본 폴더에서 `git pull --ff-only`, `git worktree remove <경로>`, `git branch -d <branch>` 를 한 뒤 원격의 작업 branch 를 지운다. git 이 거절하면 강제로 지우지 않고 무엇이 남았는지 본다.

## 리뷰
- PR 을 열면 구현하지 않은 서브에이전트 하나에게 맡긴다. 이슈, 전체 diff, 저장소의 규칙을 주고, 구현한 agent 의 결론은 주지 않는다. 볼 것은 버그, 이슈의 끝나는 기준을 채웠는지, 저장소의 규칙을 어긴 곳이다.
- 결과를 PR 댓글로 남긴다. 리뷰한 commit, 찾은 것(파일과 줄, 무엇이 잘못되는지), 찾은 것이 없으면 없다는 것을 적는다. 서브에이전트가 한 리뷰라고 밝힌다.
- 찾은 것은 맞는지 직접 확인한다. 맞으면 고치고 test 한 뒤 고친 부분만 다시 리뷰한다. 틀리면 이유를 댓글로 적는다. 설계나 범위를 바꿔야 하면 사용자에게 묻는다. 두 번 고쳐도 새 버그가 나오면 멈추고 사용자에게 알린다.
- 서브에이전트를 쓸 수 없으면 리뷰하지 못했다고 승인을 요청할 때 알린다.

## 출시
사용자가 출시하자고 할 때만 한다. 버전 번호도 사용자가 정한다.
1. `develop` 을 고객에게 나갈 설정(예: Release)으로 빌드하고 test 한다.
2. `develop` 에서 `main` 으로 PR 을 연다. 담긴 이슈를 모두 적는다. 리뷰와 승인은 다른 PR 과 같다. 리뷰는 이미 리뷰한 변경을 다시 보지 않고, 빠지거나 섞인 것과 함께 들어가서 생기는 문제를 본다. 고칠 것이 나오면 보통 작업처럼 `develop` 으로 PR 을 열어 고친다.
   - PR 을 연 뒤 `develop` 에 새 commit 이 들어오면 이 PR 에도 담긴다. 이슈 목록을 고치고, 1 과 리뷰를 다시 하고, 이미 받은 승인도 다시 받는다.
3. 머지한 뒤 `main` 의 합치기 commit 에 `git tag -a vX.Y.Z` 를 붙여 tag 를 push 한다. `develop` branch 는 지우지 않는다.
4. 담긴 이슈를 `released` 로 바꾸고 닫는다.

## 출시한 버전의 급한 고침
`develop` 에 아직 내보낼 수 없는 작업이 있을 때만 쓴다. 내보내도 되는지는 사용자에게 묻는다. 이슈, 리뷰, 승인은 똑같이 한다.
1. worktree 를 `origin/main` 에서 만들어 고치고, 고객에게 나갈 설정으로 빌드하고 test 한 뒤 `main` 으로 PR 을 연다. `develop` 을 가져오지 않는다. 내보내지 않을 작업이 섞이기 때문이다.
2. 머지한 뒤 「출시」의 3 처럼 tag 를 붙인다. 버전 번호는 사용자에게 묻는다. 이슈는 아직 `in progress` 로 둔다.
3. `origin/develop` 에서 새 branch 를 만들어 `git merge origin/main` 을 하고 `develop` 으로 PR 을 연다. 빠뜨리면 다음 출시에서 버그가 다시 나온다. 이것까지 머지한 뒤 이슈를 `released` 로 바꾸고 닫는다.

## 되돌리기
작업 branch 에서 `git revert -m 1 <합치기 commit>` 을 하고 PR 을 연다. 이슈는 `in progress` 로 되돌리고, 닫혔으면 다시 연다. 되돌리는 PR 을 머지해도 `implemented` 로 바꾸지 않는다. 이미 출시한 것을 고객에게서도 바로 빼야 하면 「출시한 버전의 급한 고침」의 순서로 되돌린다. 되돌린 일을 다시 넣으려면 먼저 그 revert 를 revert 한다. 그러지 않으면 예전 변경이 빠진다.

## 다른 agent 와 함께 일할 때
- 다른 작업의 branch · worktree · commit 하지 않은 변경을 고치거나, stash 하거나, 지우지 않는다.
- 기본 폴더의 변경 때문에 `git pull` 이 막히면 멈추고, 막은 파일을 사용자에게 알린다.
- 이슈가 이미 `in progress` 이면 누가 하고 있는지 사용자에게 묻는다.

## 저장소에 적용할 때
- 서버에서 `main` 과 `develop` 을 보호 branch 로 두고 직접 push 를 막는다. 라벨 4개를 만든다.
- 이 skill 폴더의 `hooks/pre-commit` 과 `hooks/pre-push` 를 `git rev-parse --git-path hooks` 가 알려 주는 폴더에 복사한다. 같은 이름이 있으면 덮어쓰지 않고 사용자에게 묻는다. hook 은 그 PC 에서만 걸리므로 서버 설정을 대신하지 못한다.
- hook 이 막으면 `--no-verify` 로 넘기지 않는다. 자기가 고친 것이면 새 작업 branch 에서 commit 한 뒤 기본 폴더를 다시 `develop` 으로 바꾼다.
