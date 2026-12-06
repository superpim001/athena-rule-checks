"""_common.py: tiny shared helpers for the Athena delivery-pack checks.
Exit codes used by every script: 0 = PASS, 1 = BLOCK (the check says no), 2 = usage/input error, 3 = not run / needs a person.
This file and every check here never delete or overwrite anything. Outputs use exclusive-create."""
import sys
sys.dont_write_bytecode = True
import os, re, json, hashlib, sqlite3, subprocess, time

OK, BLOCK, USAGE, PENDING = 0, 1, 2, 3
SHARED = "/home/box/shared"
TOOLS = SHARED + "/skills-library/code-motion-film-tools"
CHAT_DB = "/home/box/agent-data/search-index.db"
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = HERE + "/state"
LOGS = HERE + "/logs"

def finish(name, problems, ok_msg, notes=()):
    for n in notes:
        print("note: " + n)
    for p in problems:
        print("BLOCK " + p)
    if problems:
        print(f"RESULT {name}: BLOCK ({len(problems)} problem(s))")
        return BLOCK
    print(f"RESULT {name}: PASS - {ok_msg}")
    return OK

def usage_error(msg):
    print("USAGE ERROR: " + msg)
    return USAGE

def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def write_new(path, text):
    """exclusive create: refuses to overwrite an existing file."""
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "x", encoding="utf-8") as f:
        f.write(text)

def append_line(path, line):
    """append only (never rewrites earlier lines)."""
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line.rstrip("\n") + "\n")

def norm(s):
    s = s.lower()
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2013", "-"), ("\u2014", "-")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()

def ffprobe_json(args):
    r = subprocess.run(["ffprobe", "-v", "error", "-of", "json"] + args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffprobe failed: " + r.stderr.strip()[:200])
    return json.loads(r.stdout)

def verify_user_quote(quote, db=CHAT_DB):
    """Read-only lookup of Jose's quote in the chat index (user messages only).
    returns (True/False/None, detail). None = could not check (db unreadable)."""
    q = norm(quote).strip('"\' ')
    if len(q) < 12:
        return False, "quote too short (need 12+ characters of Jose's real words)"
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        sql = ("select agent_id, timestamp_ms from messages where role='user' and "
               "instr(lower(replace(replace(replace(replace(body,char(8217),''''),char(8220),'\"'),char(8221),'\"'),char(8211),'-')), ?)>0 "
               "order by timestamp_ms desc limit 1")
        row = c.execute(sql, (q,)).fetchone()
        c.close()
    except Exception as e:
        return None, "could not read chat index: " + str(e)[:150]
    if row:
        return True, f"found in a user message (agent {row[0][:8]}, t={row[1]})"
    return False, "not found in any user message in the chat index"
