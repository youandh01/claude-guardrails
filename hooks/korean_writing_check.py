"""korean-writing skill 의 「쓰지 않는 표현」을 강제하는 hook.

Stop        : 에이전트의 마지막 답에 막는 표현이 있거나 답이 거의 영어면 다시 쓰게 한다.
              파일을 고친 턴인데 답에 「남은 일:」 줄이 없어도 다시 쓰게 한다.
              「남은 일」의 항목에 남긴 이유(REASONS)가 없으면 그 일을 하거나 이유를 붙이게 한다. 거짓 이유는 보지 못한다.
              항목만 읽고 무슨 일인지 알 수 없으면(unclear) 풀어 쓰게 한다.
              ANNOUNCE 와 SEVERAL 은 맞는 말도 자주 잡아 답에서는 기록만 한다.
PreToolUse  : 글 파일(Edit · Write)에 막는 표현을 새로 넣으면 저장을 막는다.
              막지 않을 때는 세션의 첫 한국어 글 저장에 원칙을, 다시 볼 표현이 있으면 그 목록을 붙인다.
PostToolUse : 턴에서 처음 파일을 고치거나 commit 하면 「남은 일:」 줄을 미리 알린다. 답을 다 쓴 뒤 Stop 이
              돌려보내는 왕복을 줄이려는 것이다. 알렸다는 표시는 Stop 이 지운다.
검사한 결과는 모두 LOG 파일(jsonl)에 한 줄씩 남는다. 걸린 낱말은 앞뒤 20자와 함께 matches 에 남는다. 경로는 환경 변수 KOREAN_WRITING_LOG 로 바꿀 수 있다.
표현 목록을 바꾸면 skills/korean-writing/SKILL.md 의 표도 같이 바꾼다.
"""
import json
import os
import re
import sys
import tempfile
from datetime import datetime

LOG = os.environ.get("KOREAN_WRITING_LOG", os.path.join(os.path.expanduser("~"), ".claude", "korean-writing-hits.jsonl"))
TEXT_EXT = {".cpp", ".h", ".hpp", ".rc", ".js", ".mjs", ".ts", ".html", ".md", ".txt"}
SKIP_PATH = re.compile(r"[\\/](tests?|korean-writing|prompt-reports)[\\/]|korean_writing_check", re.I)

# (정규식, 이유, 대신 쓸 말)
# 에이전트가 자기 할 일을 말하는 답에서는 맞는 말이다. 파일을 저장할 때만 막는다.
ANNOUNCE = (r"알려\s?드립니다", "창 · 프로그램이 사람처럼 말함", "사실만 쓴다")
BLOCK = [
    ANNOUNCE,
    (r"그대로 두시면 됩니다", "안심시키는 말", "뺀다"),
    (r"되는 채로|채로 켜지", "번역투", "~될 때"),
    (r"몸통|곁 프로그램|얇은 층|잇는 선|뿌리 문서|못 박", "지어낸 비유어", "그 분야에서 쓰는 말"),
    (r"단추", "영어를 피하려 지어낸 말", "버튼"),
    (r"하시기 바랍니다|(?<!주)(?<!주 )(?<!마)십시오", "명령은 「~해 주십시오」 하나(금지는 「~지 마십시오」)", "~해 주십시오"),
    (r"결론적으로|종합하면|핵심은 다음과 같|라고 할 수 있습니다|하는 것이 중요합니다", "AI 상투구", "빼고 바로 말한다"),
]
WARN = [
    (r"돌릴 수 있는|돌려 보", "run 직역"),
    (r"저절로|스스로", "사물이 움직임"),
    (r"[가-힣]+[이가] 아닙니다\.", "부정으로 맺음"),
    (r"에 대하여|에 의해|를 통해|에 있어|그럼에도 불구하고|하는 중이다|해당 |클릭하여", "번역투"),
    (r"갈래|도장", "지어낸 말일 수 있음"),
    (r"되어지|보여지|쓰여지", "이중 피동"),
    (r"[는을] 것이다\.|하는 바이다", "형식명사로 끝을 미룸"),
    (r"[이가게] 아니라", "X가 아니라 Y 대조"),
]
# 파일을 고친 턴은 답을 「남은 일: …」 한 줄로 끝낸다
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
COMMIT_CMD = re.compile(r"\bgit\b[^|;&\n]*\s(?:commit|merge)\b|\s--merge\b")
REMAINING = re.compile(r"^\s*(?:\*\*)?남은 일(?:\*\*)?\s*:", re.M)
REASONS = ("사용자 결정", "대기", "나중에", "실행 중")
REASON = re.compile(r"^\W*(?:%s)\W*:\W*\w" % "|".join(REASONS))
BULLET = re.compile(r"^\s{0,3}(?:[-*+]|\d+[.)])\s+(.*)$")
REMAINING_FORM = ("「남은 일: 없음」, 하나면 「남은 일: <이유>: <할 일>」, 여럿이면 「남은 일:」 아래에 "
                  "「- <이유>: <할 일>」을 한 줄에 하나씩. 이유는 넷뿐이다: 사용자 결정(사용자가 정하거나 직접 해야 함) · "
                  "대기(다른 사람의 답이나 외부 사건. 누구의 무엇인지 적는다) · 나중에(사용자가 나중에 하자고 함) · "
                  "실행 중(지금 background 에서 돌고 있음)")
# 뜻풀이 없이 쓴 내부 번호. V13 같은 제품 버전, L0 · L1 문서 층, F5 같은 키 이름은 뺀다.
CODE = re.compile(r"(?<![\w./-])(?:E\d{4}|(?:STORY|EPIC|ADR|FRD|PRD)-[\w-]*\d|(?![VLF]\d)[A-Z]{1,2}\d{1,2}"
                  r"|\d{1,2}번(?!째|\s*(?:더|이상|만|씩|연속)))(?![\w.-])(?!\s*[(:])")
ITEM_FORM = ("항목 하나에 일 하나만, 이 줄만 읽어도 무엇을 하는 일인지 알 수 있는 구절로 쓴다"
             "(「버튼 누름」 → 「버튼을 누를 때 작아지는지 설치된 창에서 보기」). 번호에는 괄호로 뜻을 붙이고, "
             "사용자가 정할 일은 무엇 가운데 고르는지 쓴다")
SEVERAL = "여러 일을 한 줄에 이어 적음"
UNCLEAR = "「남은 일」에 이 줄만 읽어서는 무슨 일인지 알 수 없는 항목이 있다. " + ITEM_FORM + ".\n고칠 항목:\n"
REMAINING_NOTE = ("이 턴은 파일을 고쳤다. 지금 할 수 있는 일은 끝내고 답한다. 답의 마지막에 「남은 일」을 둔다. 모양: "
                  + REMAINING_FORM + ". " + ITEM_FORM + ".")
UNFINISHED = ("「남은 일」에 이유 없이 남긴 일이 있다. 지금 할 수 있는 일이면 이유를 붙이지 말고 그 일을 끝낸 뒤 다시 답하라. "
              "정말 이어 갈 수 없는 일에만 이유를 붙인다. 모양: " + REMAINING_FORM + ".\n이유가 없는 항목:\n")
PRINCIPLES = (
    "사람이 읽을 한국어 글을 쓰고 있다. korean-writing skill 원칙: 결론 먼저 · 한 문장에 한 가지 · "
    "업계에서 실제로 쓰는 말(우리말로 지어내지도, 영어를 직역하지도 않는다) · 사물을 사람처럼 쓰지 않는다 · "
    "화면 문구는 사실 하나와 다음에 할 일 하나. 자세한 것은 korean-writing skill."
)


def strip_quoted(text, prose):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", " ", text)
    if prose:  # 답 · 문서에서 남의 말을 인용한 곳은 검사하지 않는다
        text = re.sub(r"「[^」\n]*」|\"[^\"\n]*\"|“[^”\n]*”|\([^)\n]*\.(?:md|py|js|cpp|h)\)", " ", text)
        text = re.sub(r"\]\([^)]*\)|[A-Za-z]:[\\/][^\s)]*", " ", text)
    return text


def find(rules, new, old=""):
    hits = []
    for rule in rules:
        n = len(re.findall(rule[0], new))
        if n > len(re.findall(rule[0], old)):
            hits.append(rule)
    return hits


def matches(hits, text):
    """걸린 낱말과 앞뒤 20자. 경고가 맞게 걸렸는지 기록으로 가리려고 남긴다."""
    out = []
    for h in hits:
        if h not in BLOCK and h not in WARN:
            continue
        for m in list(re.finditer(h[0], text))[:3]:
            out.append(text[max(0, m.start() - 20):m.end() + 20].replace("\n", " "))
    return out


def log(event, data, hits, blocked, extra=None, text=""):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        rec = {"ts": datetime.now().isoformat(timespec="seconds"), "event": event,
               "session": data.get("session_id", "")[:8], "cwd": data.get("cwd", ""),
               "hits": [h[1] for h in hits], "matches": matches(hits, text), "blocked": blocked}
        rec.update(extra or {})
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def block_lines(hits):
    return "\n".join(f"- {h[1]}: /{h[0]}/ → {h[2]}" for h in hits)


def is_prompt(rec):
    """사용자가 보낸 프롬프트인가 (도구 결과 · 시스템이 넣은 메시지가 아니라)."""
    if rec.get("type") != "user" or rec.get("isMeta"):
        return False
    content = (rec.get("message") or {}).get("content")
    if isinstance(content, str):
        return True
    return isinstance(content, list) and not any(
        isinstance(c, dict) and c.get("type") == "tool_result" for c in content)


def changed_files(rec):
    """이 assistant 기록이 파일을 고치거나 commit · 병합했나."""
    for c in (rec.get("message") or {}).get("content") or []:
        if not isinstance(c, dict) or c.get("type") != "tool_use":
            continue
        if c.get("name") in WRITE_TOOLS:
            return True
        if c.get("name") in ("Bash", "PowerShell") and \
                COMMIT_CMD.search((c.get("input") or {}).get("command") or ""):
            return True
    return False


def turn_changed_files(transcript_path):
    """마지막 프롬프트 뒤로 파일을 고친 도구 호출이 있었나. 기록을 못 읽으면 False."""
    try:
        with open(transcript_path, encoding="utf-8") as f:
            recs = [json.loads(line) for line in f if line.strip()]
    except (OSError, ValueError, TypeError):
        return False
    for rec in reversed(recs):
        if is_prompt(rec):
            return False
        if rec.get("type") == "assistant" and changed_files(rec):
            return True
    return False


def remaining_items(text):
    """마지막 「남은 일」의 항목들. 「남은 일」이 없거나 「없음」이면 빈 목록."""
    text = re.sub(r"```.*?(?:```|\Z)", " ", text, flags=re.S)
    found = list(REMAINING.finditer(text))
    if not found:
        return []
    head, *lines = text[found[-1].end():].split("\n")
    head = head.strip(" \t\r*")
    if re.fullmatch(r"없음[.。]?", head):
        return []
    items = [head] if head else []
    if not head and lines and not lines[0].strip():
        lines = lines[1:]
    for line in lines:
        bullet = BULLET.match(line)
        if bullet:
            items.append(bullet.group(1).strip())
        elif not line.strip() or not line.startswith((" ", "\t")):
            break
    if not items:
        return ["(「남은 일:」 뒤가 비어 있음)"]
    return items


def items_without_reason(text):
    return [item for item in remaining_items(text) if not REASON.match(item)]


def unclear(item):
    """이유가 붙은 항목이 이 줄만으로 알 수 없는 까닭. 알 수 있으면 None."""
    reason, _, body = item.partition(":")
    body = re.sub(r"`[^`]*`|「[^」]*」|\"[^\"]*\"", "〃", body)
    code = CODE.search(body)
    first = re.split(r"\.(?:\s|$)", re.sub(r"\([^)]*\)", "", body))[0].strip(" *")
    if code and CODE.search(re.sub(r"\([^)]*\)", "", body)):
        return "번호 %s 의 뜻이 없음" % code.group(0)
    by_comma = re.split(r",\s+", first)
    by_dot = re.split(r",\s+|\s·\s", first)
    sentence = re.search(r"[는할될을]지(?:\s|$)", first) or any(re.search(r"(?:[고며면서]|니다)$", x) for x in by_comma)
    if "사용자 결정" in reason and re.search(r"(?:처리|검토|결정|정하기)$", first) and not re.search(r"[가-힣]지(?:\s|$)", first):
        return "무엇 가운데 고르는지 없음"
    if (len(by_comma) >= 3 or len(by_dot) >= 4) and not sentence:
        return SEVERAL
    return None


def remaining_mark(data):
    return os.path.join(tempfile.gettempdir(), "korean_writing_remaining", data.get("session_id") or "none")


def on_post_tool(data):
    tool, inp = data.get("tool_name"), data.get("tool_input") or {}
    if tool not in WRITE_TOOLS and not (tool in ("Bash", "PowerShell") and COMMIT_CMD.search(inp.get("command") or "")):
        return
    mark = remaining_mark(data)
    if os.path.exists(mark):
        return
    os.makedirs(os.path.dirname(mark), exist_ok=True)
    open(mark, "w").close()
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
        "additionalContext": REMAINING_NOTE}}, ensure_ascii=False))


def on_stop(data):
    try:
        os.remove(remaining_mark(data))
    except OSError:
        pass
    text = data.get("last_assistant_message") or ""
    body = strip_quoted(text, prose=True)
    hits = [h for h in find(BLOCK, body) if h is not ANNOUNCE]
    if not REMAINING.search(text) and turn_changed_files(data.get("transcript_path") or ""):
        hits.append(("남은 일", "파일을 고친 턴인데 남은 일 줄이 없음", "답 끝에 더한다. 모양: " + REMAINING_FORM + ""))
    hangul = len(re.findall(r"[가-힣]", body))
    latin = len(re.findall(r"[A-Za-z]", body))
    if hangul + latin > 300 and hangul / (hangul + latin) < 0.3:
        hits.append(("영문 비율", "답이 거의 영어", "한국어로 다시 쓴다"))
    warns = find([ANNOUNCE] + WARN, body)
    reasons = []
    if hits:
        reasons.append("마지막 답이 korean-writing skill 에 맞지 않는다. 내용은 그대로 두고, 아래만 고친 답을 짧게 다시 써라.\n"
                       + block_lines(hits))
    left = items_without_reason(text)
    if left:
        reasons.append(UNFINISHED + "\n".join("- " + item[:120] for item in left))
        hits.append(("남은 일 이유", "남은 일에 이유가 없음", "끝내거나 이유를 붙인다"))
    vague = [(item, why) for item in remaining_items(text) if item not in left for why in [unclear(item)] if why]
    warns += [("남은 일 설명", why, "한 줄에 하나씩 쓴다") for _, why in vague if why == SEVERAL]
    vague = [(item, why) for item, why in vague if why != SEVERAL]
    if vague:
        reasons.append(UNCLEAR + "\n".join("- %s (%s)" % (item[:120], why) for item, why in vague))
        hits += [("남은 일 설명", why, "풀어 쓴다") for _, why in vague]
    if data.get("stop_hook_active") or not hits:
        log("Stop", data, hits + warns, False, text=body)
        return
    log("Stop", data, hits + warns, True, text=body)
    print(json.dumps({"decision": "block", "reason": "\n\n".join(reasons)}, ensure_ascii=False))


def on_pre_tool(data):
    inp = data.get("tool_input") or {}
    path = inp.get("file_path") or ""
    if os.path.splitext(path)[1].lower() not in TEXT_EXT or SKIP_PATH.search(path):
        return
    if "edits" in inp:
        new = "\n".join(e.get("new_string", "") for e in inp["edits"])
        old = "\n".join(e.get("old_string", "") for e in inp["edits"])
    else:
        new, old = inp.get("new_string", inp.get("content", "")), inp.get("old_string", "")
    if not re.search(r"[가-힣]", new):
        return
    prose = path.lower().endswith((".md", ".txt"))
    new_s, old_s = strip_quoted(new, prose), strip_quoted(old, prose)
    hits, warns = find(BLOCK, new_s, old_s), find(WARN, new_s, old_s)
    if hits:
        log("PreToolUse", data, hits + warns, True, {"file": path}, new_s)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "korean-writing skill 이 쓰지 않는 표현을 새로 넣었다. 고쳐서 다시 저장하라.\n"
            + block_lines(hits)}}, ensure_ascii=False))
        return
    notes = []
    mark = os.path.join(tempfile.gettempdir(), "korean_writing", data.get("session_id", "none"))
    if not os.path.exists(mark):
        os.makedirs(os.path.dirname(mark), exist_ok=True)
        open(mark, "w").close()
        notes.append(PRINCIPLES)
    if warns:
        log("PreToolUse", data, warns, False, {"file": path}, new_s)
        notes.append("다시 볼 표현(문맥상 맞으면 그대로 둔다): " + " · ".join(f"{w[1]} /{w[0]}/" for w in warns))
    if notes:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
            "additionalContext": "\n".join(notes)}}, ensure_ascii=False))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    event = data.get("hook_event_name")
    if event == "Stop":
        on_stop(data)
    elif event == "PreToolUse":
        on_pre_tool(data)
    elif event == "PostToolUse":
        on_post_tool(data)


if __name__ == "__main__":
    main()
