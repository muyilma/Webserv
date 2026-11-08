#!/usr/bin/env python3
import html
import json
import os
import re
import secrets
import sys
import time
from urllib.parse import parse_qs

SESSION_DIR = "/tmp/webserv_demo_sessions"
YEAR = 365 * 24 * 3600

query = parse_qs(os.environ.get("QUERY_STRING", ""))
action = query.get("action", [""])[0]

form = {}
if os.environ.get("REQUEST_METHOD") == "POST":
    form = parse_qs(sys.stdin.read())

raw_cookie = os.environ.get("HTTP_COOKIE", "")
cookies = {}
for part in raw_cookie.split(";"):
    if "=" in part:
        name, value = part.strip().split("=", 1)
        cookies[name] = value

set_cookies = []
message = ""


def set_cookie(name, value, extra=""):
    set_cookies.append(f"{name}={value}; Path=/cookies.py{extra}")
    cookies[name] = value


def delete_cookie(name):
    set_cookies.append(f"{name}=; Path=/cookies.py; Max-Age=0")
    cookies.pop(name, None)


def session_file(sid):
    return os.path.join(SESSION_DIR, sid + ".json")


def session_exists(sid):
    return re.fullmatch(r"[0-9a-f]{32}", sid) and os.path.exists(session_file(sid))


def load_session(sid):
    with open(session_file(sid)) as f:
        return json.load(f)


def save_session(sid, session):
    with open(session_file(sid), "w") as f:
        json.dump(session, f)


os.makedirs(SESSION_DIR, exist_ok=True)

sid = cookies.get("sid", "")
session = {}
if session_exists(sid):
    session = load_session(sid)
else:
    sid = ""

if action == "join":
    wanted = form.get("sid", [""])[0].strip()
    if session_exists(wanted):
        sid = wanted
        session = load_session(sid)
        set_cookie("sid", sid, "; HttpOnly")
        message = "This browser now uses that session: the server knows you only by the sid."
    else:
        message = "There is no such session on the server."

if action == "clear":
    for name in list(cookies):
        delete_cookie(name)
    if sid:
        os.remove(session_file(sid))
    sid = ""
    session = {}
    message = "All cookies were deleted and the session on the server was removed. Click 'Reload' to start a new session."
else:
    if not sid:
        sid = secrets.token_hex(16)
        session = {"created": time.strftime("%H:%M:%S"), "requests": 0}
        set_cookie("sid", sid, "; HttpOnly")
    session["requests"] = session.get("requests", 0) + 1

    if action == "login":
        name = form.get("name", [""])[0].strip()[:40]
        if name:
            session["name"] = name
    elif action == "logout":
        session.pop("name", None)
        message = "Logged out."

    visits = cookies.get("visits", "0")
    if visits.isdigit():
        visits = int(visits) + 1
    else:
        visits = 1
    set_cookie("visits", str(visits), f"; Max-Age={YEAR}")

    save_session(sid, session)

if session.get("name"):
    name = html.escape(session["name"])
    login = f'<p>Welcome, <b>{name}</b>! <a href="/cookies.py?action=logout">Log out</a></p>'
elif action == "clear":
    login = ""
else:
    login = """<form method="POST" action="/cookies.py?action=login">
        <input name="name" placeholder="Your name" required><button>Log in</button>
    </form>"""

session_rows = ""
for fname in sorted(os.listdir(SESSION_DIR)):
    other_sid = fname.removesuffix(".json")
    other = load_session(other_sid)
    you = " (you)" if other_sid == sid else ""
    other_name = html.escape(other.get("name", "-"))
    session_rows += f"<tr><td><code>{other_sid[:8]}…</code>{you}</td><td>{other_name}</td><td>{other.get('requests', 0)}</td></tr>\n"

if message:
    message = f"<p><b>{html.escape(message)}</b></p>"

if raw_cookie:
    cookie_header = html.escape("Cookie: " + raw_cookie)
else:
    cookie_header = "(no Cookie header: the browser has no cookie for this page)"

if set_cookies:
    set_cookie_lines = html.escape("\n".join("Set-Cookie: " + c for c in set_cookies))
else:
    set_cookie_lines = "(no Set-Cookie in this response)"

if session:
    session_json = html.escape(json.dumps(session, ensure_ascii=False, indent=2))
    session_path = session_file(sid)
else:
    session_json = "(no session)"
    session_path = "-"

visit_count = html.escape(cookies.get("visits", "-"))

print("Content-Type: text/html; charset=UTF-8\r")
for line in set_cookies:
    print(f"Set-Cookie: {line}\r")
print("\r")
print(f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Cookies and sessions</title>
</head>
<body>
    <p><a href="/">Home</a></p>
    <h1>Cookies and sessions</h1>
    {message}
    <h2>Visit counter (cookie)</h2>
    <p>You opened this page <b>{visit_count}</b> times. The number is kept in the <code>visits</code> cookie in your browser.</p>
    <h2>Login (session)</h2>
    {login}
    <p>Requests in this session: {session.get("requests", 0)}</p>
    <p>Your session id (sid): <code>{sid or "-"}</code></p>
    <p>
        <a href="/cookies.py">Reload</a> ·
        <a href="/cookies.py?action=clear">Delete all cookies</a>
    </p>
    <h2>Join another session</h2>
    <p>Paste the sid from another browser here: the server will think you own that session.</p>
    <form method="POST" action="/cookies.py?action=join">
        <input name="sid" size="40" placeholder="32 character sid" required><button>Join</button>
    </form>
    <h2>Sessions on the server</h2>
    <table border="1" cellpadding="4">
        <tr><th>sid</th><th>name</th><th>requests</th></tr>
        {session_rows}
    </table>
    <h2>Cookie panel</h2>
    <h3>1. The <code>Cookie</code> header the browser sent with this request</h3>
    <pre>{cookie_header}</pre>
    <h3>2. The <code>Set-Cookie</code> lines the server sent in this response</h3>
    <pre>{set_cookie_lines}</pre>
    <h3>3. The session stored on the server</h3>
    <p>File: <code>{session_path}</code></p>
    <pre>{session_json}</pre>
</body>
</html>""")
