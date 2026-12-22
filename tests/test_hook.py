import json, os, subprocess, sys

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "korean_writing_check.py")
env = dict(os.environ, KOREAN_WRITING_LOG=os.path.join(os.path.dirname(__file__), "test-hits.jsonl"))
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
    ("stop 평범한 답", "pass", {"hook_event_name": "Stop", "session_id": "t1", "last_assistant_message": "병합했습니다.\n\n- 테스트 12개 통과 (measured)\n- 남은 일: 없음"}),
    ("pre UI 새 표현", "deny", {"hook_event_name": "PreToolUse", "session_id": "t2", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/runtime/src/a.cpp", "old_string": "L\"연결 중\"", "new_string": "L\"연결이 끊겨 다시 연결합니다. 그대로 두시면 됩니다\""}}),
    ("pre 이미 있던 표현 + 경고", "context", {"hook_event_name": "PreToolUse", "session_id": "t3", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/a.js", "old_string": "\"좌석이 없습니다\"", "new_string": "\"좌석이 없습니다. 서비스가 스스로 다시 연결합니다\""}}),
    ("pre 같은 세션 두 번째, 경고 없음", "pass", {"hook_event_name": "PreToolUse", "session_id": "t3", "tool_name": "Edit", "tool_input": {"file_path": "D:/proj/a.js", "old_string": "\"a\"", "new_string": "\"다시 연결하는 중입니다\""}}),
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
if os.path.exists(env["KOREAN_WRITING_LOG"]):
    os.remove(env["KOREAN_WRITING_LOG"])
bad = 0
for name, want, data in CASES:
    r = subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(data, ensure_ascii=False).encode("utf-8"), capture_output=True, env=env)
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
with open(env["KOREAN_WRITING_LOG"], encoding="utf-8") as f:
    found = [m for line in f for m in json.loads(line).get("matches", [])]
for word in ("알려 드립니다", "게 아니라"):
    ok = any(word in m for m in found)
    bad += not ok
    print(("OK  " if ok else "FAIL"), "기록의 matches 에", word)
print("failed:", bad)
