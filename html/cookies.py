#!/usr/bin/env python3
import html
import os
import secrets
import sys
from urllib.parse import parse_qs

SESSION_DIR = "/tmp/webserv_sessions"
os.makedirs(SESSION_DIR, exist_ok=True)

cookies = {}
for part in os.environ.get("HTTP_COOKIE", "").split(";"):
    if "=" in part:
        key, value = part.strip().split("=", 1)
        cookies[key] = value

# cookie: the counter lives in the browser
visits = cookies.get("visits", "0")
visits = int(visits) + 1 if visits.isdigit() else 1
headers = ["Set-Cookie: visits=%d" % visits]

# session: the browser keeps only the id, the name stays in a file on the server
sid = cookies.get("sid", "")
if not sid.isalnum() or not os.path.exists(os.path.join(SESSION_DIR, sid)):
    sid = secrets.token_hex(16)
    headers.append("Set-Cookie: sid=%s; HttpOnly" % sid)
    open(os.path.join(SESSION_DIR, sid), "w").close()
session_file = os.path.join(SESSION_DIR, sid)

if os.environ.get("REQUEST_METHOD") == "POST":
    name = parse_qs(sys.stdin.read()).get("name", [""])[0].strip()
    with open(session_file, "w") as f:
        f.write(name)
with open(session_file) as f:
    name = f.read()

print("Content-Type: text/html; charset=UTF-8\r")
for line in headers:
    print(line + "\r")
print("\r")
print("<h1>Cookies and sessions</h1>")
print("<p>Visits (cookie): <b>%d</b></p>" % visits)
if name:
    print("<p>Logged in as <b>%s</b> (session %s)</p>" % (html.escape(name), sid))
    print('<form method="POST"><button name="name" value="">Log out</button></form>')
else:
    print('<form method="POST"><input name="name" placeholder="Your name"><button>Log in</button></form>')
print("<p>Cookie header the browser sent: <code>%s</code></p>" % html.escape(os.environ.get("HTTP_COOKIE", "(none)")))
print('<p><a href="/">Home</a></p>')
