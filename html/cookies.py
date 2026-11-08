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

# session: the browser keeps only the id, the name stays in a file on the server
headers = []
sid = cookies.get("sid", "")
if not sid.isalnum() or not os.path.exists(os.path.join(SESSION_DIR, sid)):
    sid = secrets.token_hex(16)
    headers.append("Set-Cookie: sid=%s; Path=/; HttpOnly" % sid)
    open(os.path.join(SESSION_DIR, sid), "w").close()
session_file = os.path.join(SESSION_DIR, sid)

if os.environ.get("REQUEST_METHOD") == "POST":
    name = parse_qs(sys.stdin.read()).get("name", [""])[0].strip()
    with open(session_file, "w") as f:
        f.write(name)
    # redirect after POST so F5 does not send the form again
    print("Status: 303 See Other\r")
    print("Location: /cookies.py\r")
    for line in headers:
        print(line + "\r")
    print("\r")
    sys.exit()

with open(session_file) as f:
    name = f.read()

# cookie: the button sets it in the browser, the server reads it on every request
theme = "light"
if cookies.get("theme") == "dark":
    theme = "dark"

if name:
    login = '<p>Logged in as <b>%s</b></p>\n<form method="POST" action="/cookies.py"><button name="name" value="">Log out</button></form>' % html.escape(name)
else:
    login = '<form method="POST" action="/cookies.py"><input name="name" placeholder="Your name" required><button>Log in</button></form>'

print("Content-Type: text/html; charset=UTF-8\r")
for line in headers:
    print(line + "\r")
print("\r")
print("""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Cookies and sessions</title>
    <style>body.dark { background: #111; color: #eee; }</style>
</head>
<body class="%s">
    <p><a href="/">Home</a></p>
    <h1>Cookies and sessions</h1>
    <h2>Theme (cookie)</h2>
    <button onclick="toggleTheme()">Change theme</button>
    <h2>Login (session)</h2>
    %s
    <script>
        function toggleTheme() {
            var theme = "dark";
            if (document.body.className === "dark")
                theme = "light";
            document.body.className = theme;
            document.cookie = "theme=" + theme + "; Path=/; Max-Age=31536000";
        }
    </script>
</body>
</html>""" % (theme, login))
