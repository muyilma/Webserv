#!/usr/bin/env python3
import os
import secrets

SESSION_DIR = "/tmp/webserv_sessions"
os.makedirs(SESSION_DIR, exist_ok=True)

cookies = {}
for part in os.environ.get("HTTP_COOKIE", "").split(";"):
    if "=" in part:
        key, value = part.strip().split("=", 1)
        cookies[key] = value

# session: the browser keeps only the id, the counter stays in a file on the server
headers = []
sid = cookies.get("sid", "")
if not sid.isalnum() or not os.path.exists(os.path.join(SESSION_DIR, sid)):
    sid = secrets.token_hex(16)
    headers.append("Set-Cookie: sid=%s; Path=/; HttpOnly" % sid)
    with open(os.path.join(SESSION_DIR, sid), "w") as f:
        f.write("0")
session_file = os.path.join(SESSION_DIR, sid)

with open(session_file) as f:
    visits = f.read()
if visits.isdigit():
    visits = int(visits) + 1
else:
    visits = 1
with open(session_file, "w") as f:
    f.write(str(visits))

# cookie: the button sets it in the browser, the server reads it on every request
theme = "light"
if cookies.get("theme") == "dark":
    theme = "dark"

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
    <h2>Visits (session)</h2>
    <p>The server has seen this browser <b>%d</b> times.</p>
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
</html>""" % (theme, visits))
