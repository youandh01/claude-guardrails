---
name: git-flow
description: git 저장소에서 파일을 고치기 전, commit · 합치기 · push · 출시 · 급한 고침 · 되돌리기를 하기 전에 읽는다. main(출시한 코드) · develop(다음 출시) · 작업 branch 로 일하는 순서와, 여러 agent 가 한 저장소에서 동시에 일할 때 서로의 작업을 막거나 지우지 않는 규칙을 담는다. 「branch 만들어 / commit 해 / 합쳐 / 올려 / 출시하자 / 되돌려」 로 발동. develop branch 가 없는 저장소는 그 저장소의 방식을 따른다.
---

# git flow: main, develop, 작업 branch

빌드와 test 명령, push 할 원격, merge request 를 쓰는지는 저장소의 AGENTS.md 나 CLAUDE.md 를 따른다. 적혀 있지 않으면 push 하기 전에 사용자에게 묻는다. `develop` 이 없는 저장소에 이 방식을 새로 들이는 것은 사용자가 정한다.

## branch
- `main`: 출시한 코드. 출시와 급한 고침 때만 바뀐다. `main` 을 바꾼 급한 고침은 바로 이어서 `develop` 에도 합친다.
- `develop`: 다음에 출시할 코드. 늘 빌드되고 test 를 통과한다. 직접 commit 하지 않고 합치기로만 바꾼다.
- 작업 branch: 일 하나에 하나. `develop` 에서 만들고(예외: 「출시한 버전의 급한 고침」은 `main` 에서), `develop` 에 합친 뒤 지운다. 이름은 `feat/` · `fix/` · `docs/` · `refactor/` · `chore/` 뒤에 영어로 짧게 쓴다. 도구가 만든 이름(`claude/...`)은 바꾸지 않는다.
- 시험 branch: `spike/` 로 시작한다. 합치지 않는다. 쓸 코드는 작업 branch 에서 다시 만든다.

저장소의 기본 폴더(처음 clone 한 폴더)에는 늘 `develop` 을 열어 둔다. 아래에서 「develop 폴더」라 부른다. `main` 은 어느 폴더에도 열어 두지 않는다.

## 작업 순서
1. **worktree 를 따로 만든다.** `git worktree add -b <branch> <경로> develop`. 도구가 만들어 준 worktree 가 있으면 그것을 쓰고, `develop` 에서 시작했는지 본다. 아니면 commit 하기 전에 `git merge develop` 을 한다. develop 폴더에서는 파일을 고치지 않는다. 그 폴더에 commit 하지 않은 변경이 있으면 다른 작업의 합치기가 막힌다.
2. **작게 commit 한다.** commit 하나에 변경 하나. `git add -A` 대신 고친 파일을 골라 담고, 키 · 비밀번호 · 고객 자료가 없는지 `git diff --cached` 로 본다. 메시지의 첫 줄은 무엇이 달라지는지, 본문은 왜 그렇게 했는지 쓴다. 언어와 모양은 그 저장소의 최근 commit 을 따른다.
3. **`develop` 을 작업 branch 로 가져온다.** 원격에 새 commit 이 있을 수 있으면 먼저 develop 폴더에서 `git pull --ff-only` 를 한다. 그다음 작업 worktree 에서 `git merge develop`. 충돌은 여기서 풀고, 상대 변경의 이유를 commit 에서 확인한다. 양쪽을 함께 살릴 수 없으면 사용자에게 묻는다.
4. **그 상태로 빌드하고 test 한다.** 실패하면 합치지 않는다.
5. **develop 폴더에서 합친다.** `git merge --no-ff <branch>`. 3 을 한 뒤 `develop` 이 바뀌었으면 3 부터 다시 한다. 합치기 commit 이 남아야 일 하나를 한 번에 되돌릴 수 있다.
6. **`develop` 을 push 하고, 작업 worktree 와 branch 를 지운다.** push 가 거절되면 강제로 올리지 않고, 원격에 무엇이 더 있는지 사용자에게 알린다. develop 폴더에서 `git worktree remove <경로>`, `git branch -d <branch>`. git 이 거절하면 commit 하지 않았거나 합치지 않은 것이 있다는 뜻이다. 강제로 지우지 않고 무엇이 남았는지 본다.

## 출시
사용자가 출시하자고 할 때만 한다. 버전 번호도 사용자가 정한다.
1. 출시할 `develop` 의 commit 을 고객에게 나갈 설정(예: Release)으로 빌드하고 test 한다.
2. `git fetch . <commit>:main` 으로 `main` 을 그 commit 까지 옮긴다. `main` 이 어느 worktree 에 열려 있어서 거절되면 그 worktree 를 사용자에게 알린다. non-fast-forward 로 거절되면 `main` 의 급한 고침이 `develop` 에 들어오지 않은 것이다. 강제로 옮기지 않고, 작업 branch 에서 `git merge main` 을 해 `develop` 에 합친 뒤 1 부터 다시 한다.
3. `git tag -a vX.Y.Z <commit> -m "<출시 내용>"` 을 붙이고 `main` 과 tag 를 push 한다.

## 출시한 버전의 급한 고침
`develop` 에 아직 내보낼 수 없는 작업이 있을 때만 쓴다. 내보내도 되는지는 사용자에게 묻는다. 내보내도 되면 「작업 순서」대로 고치고 「출시」를 한다.
1. `git worktree add -b fix/<이름> <경로> main` 으로 `main` 에서 시작해 고친다. 이때는 `develop` 을 가져오지 않는다. 내보내지 않을 작업이 섞이기 때문이다.
2. 사용자가 내보내자고 하면 `fix/<이름>` 의 마지막 commit 으로 「출시」를 1 부터 한다.
3. 같은 branch 를 「작업 순서」 3 부터 따라 `develop` 에도 합친다. 빠뜨리면 다음 출시에서 버그가 다시 나온다.

## 다른 agent 와 함께 일할 때
- 다른 작업의 branch · worktree · commit 하지 않은 변경을 고치거나, stash 하거나, 지우지 않는다.
- develop 폴더의 변경 때문에 합치기가 막히면 멈추고, 막은 파일을 사용자에게 알린다.
- 합치기는 한 번에 하나씩 한다. develop 폴더에서 다른 합치기가 진행 중이거나 `index.lock` 이 있으면 끝날 때까지 기다린다. 직접 취소하거나 지우지 않는다.

## 되돌리기
- 합친 일은 작업 branch 에서 `git revert -m 1 <합치기 commit>` 으로 되돌리고 「작업 순서」대로 합친다. 되돌린 일을 다시 넣으려면 먼저 그 revert 를 revert 한다. 그러지 않으면 예전 변경이 빠진다.
- `main` · `develop` · push 한 branch 의 이력은 고쳐 쓰지 않는다: `reset --hard` · `rebase` · `commit --amend` · `push --force` 금지. 키나 고객 자료가 이력에 들어가 고쳐 써야 하면 사용자에게 먼저 묻는다.

## 직접 commit 을 막는 hook
이 skill 폴더의 `hooks/pre-commit` 은 `main` 과 `develop` 에 직접 commit 하는 것을 막고, 합치기 commit 은 통과시킨다. 저장소에 적용할 때 `git rev-parse --git-path hooks` 가 알려 주는 폴더에 복사한다. 이미 `pre-commit` 이 있으면 덮어쓰지 않고 사용자에게 묻는다. worktree 에도 함께 걸린다. hook 이 막으면 `--no-verify` 로 넘기지 않고, 자기가 고친 것이면 새 작업 branch 에서 commit 한 뒤 그 폴더를 다시 `develop` 으로 바꾼다.
