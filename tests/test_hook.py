import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "korean_writing_check.py")
# 「남은 일:」 검사용 세션 기록: 마지막 프롬프트 뒤에 파일을 고친 턴, 고치지 않은 턴, commit 만 한 턴
def transcript(name, tool):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    recs = [{"type": "user", "message": {"content": "고쳐 줘"}}]
    if tool:
        recs.append({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": tool[0], "input": tool[1]}]}})
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(r, ensure_ascii=False) for r in recs))
    return path
EDITED = transcript("t-edited.jsonl", ("Edit", {"file_path": "a.md"}))
READ_ONLY = transcript("t-read.jsonl", None)
COMMITTED = transcript("t-commit.jsonl", ("Bash", {"command": "git -C D:/proj commit -m x"}))
long_en = "Yes. After the copy, the 970 PRO is ready and the drive letter stays the same. " * 6

CASES = [
    ("stop 상투구+알려드립니다", "block", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": "결론적으로 응답이 없으면 몇 초 안에 알려 드립니다."}),
    ("stop 인용 안의 표현", "pass", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": "거부된 문구는 「그대로 두시면 됩니다」 와 `좌석` 입니다."}),
    ("stop stop_hook_active", "pass", {"hook_event_name": "Stop", "session_id": "t1", "stop_hook_active": True, "last_assistant_message": "종합하면 이렇습니다."}),
    ("stop 영어 답", "block", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": long_en}),
    ("stop 해 주십시오 ok", "pass", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": "다시 실행해 주십시오. 잠시 기다려 주십시오."}),
    ("stop 확인하십시오", "block", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": "설정을 확인하십시오."}),
    ("stop 금지 「~지 마십시오」", "pass", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": "사본은 지우지 마십시오."}),
    ("stop 에이전트가 하는 「알려 드립니다」", "pass", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": "시험이 끝나면 결과를 알려 드립니다."}),
    ("pre 저장하는 글의 「알려 드립니다」", "deny", {"hook_event_name": "PreToolUse", "session_id": "t2", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/a.js", "old_string": "", "new_string": "\"끝나면 알려 드립니다\""}}),
    ("stop 평범한 답", "pass", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": "병합했습니다.\n\n- 테스트 12개 통과 (measured)\n- 남은 일: 없음"}),
    ("pre UI 새 표현", "deny", {"hook_event_name": "PreToolUse", "session_id": "t2", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/runtime/src/a.cpp", "old_string": "L\"연결 중\"", "new_string": "L\"연결이 끊겨 다시 연결합니다. 그대로 두시면 됩니다\""}}),
    ("pre 이미 있던 표현 + 경고", "context", {"hook_event_name": "PreToolUse", "session_id": "t3", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/a.js", "old_string": "\"좌석이 없습니다\"", "new_string": "\"좌석이 없습니다. 서비스가 스스로 다시 연결합니다\""}}),
    ("pre 같은 세션 두 번째, 경고 없음", "pass", {"hook_event_name": "PreToolUse", "session_id": "t3", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/a.js", "old_string": "\"a\"", "new_string": "\"다시 연결하는 중입니다\""}}),
    ("pre 「표시됩니다」는 경고하지 않음", "pass", {"hook_event_name": "PreToolUse", "session_id": "t3", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/a.js", "old_string": "\"a\"", "new_string": "\"키를 생성하면 여기에 표시됩니다\""}}),
    ("pre 저장하는 글의 「~지 마십시오」", "pass", {"hook_event_name": "PreToolUse", "session_id": "t3", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/a.js", "old_string": "", "new_string": "\"PC 를 끄지 마십시오\""}}),
    ("pre test 폴더", "pass", {"hook_event_name": "PreToolUse", "session_id": "t2", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/app/test/js/t.js", "old_string": "", "new_string": "\"그대로 두시면 됩니다\""}}),
    ("pre py 파일", "pass", {"hook_event_name": "PreToolUse", "session_id": "t2", "tool_name": "Write", "tool_input": {"file_path": "D:/proj/a.py", "content": "# 결론적으로"}}),
    ("pre md 인용", "context",{"hook_event_name": "PreToolUse", "session_id": "t4", "tool_name": "Write", "tool_input": {"file_path": "D:/proj/docs/a.md", "content": "사용자는 「알려 드립니다」를 거부했다."}}),
    ("pre 같은 세션 두 번째, 대조 경고", "context", {"hook_event_name": "PreToolUse", "session_id": "t4", "tool_name": "Write", "tool_input": {"file_path": "D:/proj/docs/b.md", "content": "할 일은 새로 쓰는 게 아니라 고치는 일이다."}}),
    ("stop 고친 턴 남은 일 없음", "block", {"hook_event_name": "Stop", "session_id": "t5", "transcript_path": EDITED, "last_assistant_message": "고쳤습니다. 테스트 3개 통과 (measured)"}),
    ("stop 고친 턴 남은 일 있음", "pass", {"hook_event_name": "Stop", "session_id": "t5", "transcript_path": EDITED, "last_assistant_message": "고쳤습니다.\n\n남은 일: 없음"}),
    ("stop 읽기만 한 턴", "pass", {"hook_event_name": "Stop", "session_id": "t5", "transcript_path": READ_ONLY, "last_assistant_message": "파일 두 개를 읽었습니다."}),
    ("stop commit 한 턴 남은 일 없음", "block", {"hook_event_name": "Stop", "session_id": "t5", "transcript_path": COMMITTED, "last_assistant_message": "commit 했습니다."}),
    ("남은 일 이유 없는 한 줄", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 전체 테스트, 병합'}),
    ("남은 일 이유 있는 한 줄", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 사용자 결정: 병합할지'}),
    ("남은 일 목록에 모두 이유", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일:\n- 대기: 총무팀의 유예 시간 결정\n- **실행 중**: 전체 테스트\n\n병합할까요?'}),
    ("남은 일 목록에 하나만 이유 없음", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n**남은 일:**\n\n- 대기: 총무팀의 답\n- 화면 확인'}),
    ("남은 일 이유 뒤가 빔", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 대기:'}),
    ("남은 일 없음 뒤에 덧붙임", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 없음. 다만 화면은 보지 않았습니다.'}),
    ("남은 일 뒤가 빔", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일:'}),
    ("남은 일 다음 문단의 목록은 항목이 아님", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 나중에: 통계 화면\n\n- 고른 까닭 하나'}),
    ("남은 일 코드 블록 안의 예시", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '모양은 이렇습니다.\n```\n남은 일: 전체 테스트\n```'}),
    ("남은 일 예시 뒤의 진짜 줄", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '모양은 이렇습니다.\n```\n남은 일: 없음\n```\n\n남은 일: 전체 테스트'}),
    ("남은 일 뜻 없는 번호", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 실행 중: M9 방향 확인'}),
    ("남은 일 뜻 없는 「3번」", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 대기: 총무팀의 3번 재부팅 확인'}),
    ("남은 일 괄호로 뜻을 붙인 번호", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 실행 중: D84(설치 언어 값) 확인'}),
    ("남은 일 설명 뒤 괄호 안의 번호", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 나중에: 유스케이스 문서 쓰기(STORY-7-5)'}),
    ("남은 일 제품 버전은 번호가 아님", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 실행 중: OPR3D V13 빌드'}),
    ("남은 일 횟수는 번호가 아님", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 실행 중: 같은 test 를 3번 더 실행'}),
    ("남은 일 여러 일을 쉼표로 이음은 기록만", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 나중에: 사진 확인, 설치본 설치, 워크트리 삭제'}),
    ("남은 일 여러 일을 가운뎃점으로 이음은 기록만", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 나중에: 로그 주의 줄 아이콘 · 버튼 누름 · 어두운 알림 · 달력 확인'}),
    ("남은 일 이은 일과 뜻 없는 번호", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 실행 중: M9 확인, 설치본 설치, 워크트리 삭제'}),
    ("남은 일 선택지를 적은 결정", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 사용자 결정: 거울로 놓인 부품을 틀리게 읽는 문제를 지금 고칠지, 나중에 할지, 버릴지 고르기'}),
    ("남은 일 이어지는 문장", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 실행 중: 설치본 빌드. 끝나면 창 세 개를 확인하고, 다시 설치하고, 결과를 보냅니다'}),
    ("남은 일 대상을 나열한 한 가지 일", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 사용자 결정: 「단면」, 「맞춤」, MCP 를 고객용 도구에 넣어도 되는지'}),
    ("남은 일 고를 것이 없는 결정", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 사용자 결정: 정보 창의 「제품 ID」 칸 처리'}),
    ("남은 일 고를 것이 없는 결정을 이어 적음", "block", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 사용자 결정: 아이콘 색, 버튼 위치, 창 크기 검토'}),
    ("남은 일 고를 것이 있는 결정", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 사용자 결정: 정보 창의 「제품 ID」 칸을 지울지 정하기'}),
    ("남은 일 두 번째 Stop", "pass", {'hook_event_name': 'Stop', 'session_id': 't7', 'last_assistant_message': '고쳤습니다.\n\n남은 일: 전체 테스트', 'stop_hook_active': True}),
    ("post 읽기 명령", "pass", {"hook_event_name": "PostToolUse", "session_id": "t6", "tool_name": "Bash", "tool_input": {"command": "git -C D:/proj log -3"}}),
    ("post 턴의 첫 수정", "context", {"hook_event_name": "PostToolUse", "session_id": "t6", "tool_name": "Edit", "tool_input": {"file_path": "a.py"}}),
    ("post 같은 턴 두 번째 수정", "pass", {"hook_event_name": "PostToolUse", "session_id": "t6", "tool_name": "Write", "tool_input": {"file_path": "b.py"}}),
    ("post 뒤 Stop", "pass", {"hook_event_name": "Stop", "session_id": "t6", "last_assistant_message": "고쳤습니다.\n\n남은 일: 없음"}),
    ("post 다음 턴의 첫 commit", "context", {"hook_event_name": "PostToolUse", "session_id": "t6", "tool_name": "Bash", "tool_input": {"command": "git -C D:/proj commit -m x"}}),
]

# 지난 시험의 세션 표시를 지운다
import tempfile, shutil
shutil.rmtree(os.path.join(tempfile.gettempdir(), "korean_writing"), ignore_errors=True)
shutil.rmtree(os.path.join(tempfile.gettempdir(), "korean_writing_remaining"), ignore_errors=True)
# 경우마다 다른 기록 파일을 쓴다. 동시에 도는 hook 이 한 파일에 쓰면 줄이 깨진다
LOGS = tempfile.TemporaryDirectory()
def run(i):
    env = dict(os.environ, KOREAN_WRITING_LOG=os.path.join(LOGS.name, "%d.jsonl" % i))
    return subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(CASES[i][2], ensure_ascii=False).encode("utf-8"), capture_output=True, env=env)
# 앞 경우가 남긴 세션 표시를 읽는 경우가 있어, 같은 세션의 경우는 차례대로 실행한다
ORDERED = {"t3", "t4", "t6"}
groups = {}
for i, (_, _, data) in enumerate(CASES):
    groups.setdefault(data["session_id"] if data["session_id"] in ORDERED else i, []).append(i)
with ThreadPoolExecutor(6) as pool:
    results = dict(pair for done in pool.map(lambda g: [(i, run(i)) for i in g], groups.values()) for pair in done)
bad = 0
for i, (name, want, data) in enumerate(CASES):
    r = results[i]
    out = r.stdout.decode("utf-8").strip()
    got = "pass"
    if out:
        j = json.loads(out)
        if j.get("decision") == "block":
            got = "block"
        elif j.get("hookSpecificOutput", {}).get("permissionDecision") == "deny":
            got = "deny"
        elif j.get("hookSpecificOutput", {}).get("additionalContext"):
            got = "context"
    ok = got == want and r.returncode == 0
    bad += not ok
    print(("OK  " if ok else "FAIL"), name, "| want", want, "got", got, "| rc", r.returncode, r.stderr.decode("utf-8")[-200:])
    if out and not ok:
        print("    ", out[:300])
# 기록에 걸린 낱말이 앞뒤 문맥과 함께 남는다
logged = []
for name in os.listdir(LOGS.name):
    with open(os.path.join(LOGS.name, name), encoding="utf-8") as f:
        logged += [json.loads(line) for line in f]
found = [m for rec in logged for m in rec.get("matches", [])]
for word in ("결과를 알려 드립니다", "게 아니라"):
    ok = any(word in m for m in found)
    bad += not ok
    print(("OK  " if ok else "FAIL"), "기록의 matches 에", word)
# 돌려보내지 않은 「여러 일」도 기록에는 남는다
ok = any("여러 일을 한 줄에 이어 적음" in rec["hits"] for rec in logged)
bad += not ok
print(("OK  " if ok else "FAIL"), "기록의 hits 에 여러 일을 한 줄에")
print("failed:", bad)
