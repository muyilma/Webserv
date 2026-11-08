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
action = query.get("islem", [""])[0]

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

if action == "katil":
    wanted = form.get("sid", [""])[0].strip()
    if session_exists(wanted):
        sid = wanted
        session = load_session(sid)
        set_cookie("sid", sid, "; HttpOnly")
        message = "Bu tarayıcı artık o oturumu kullanıyor: sunucu seni sadece sid'e bakarak tanıyor."
    else:
        message = "Sunucuda böyle bir oturum yok."

if action == "sil":
    for name in list(cookies):
        delete_cookie(name)
    if sid:
        os.remove(session_file(sid))
    sid = ""
    session = {}
    message = "Bütün cookie'ler silindi ve sunucudaki oturum kaldırıldı. Yeni oturum için 'Yenile' linkine tıkla."
else:
    if not sid:
        sid = secrets.token_hex(16)
        session = {"olusturuldu": time.strftime("%H:%M:%S"), "istek_sayisi": 0}
        set_cookie("sid", sid, "; HttpOnly")
    session["istek_sayisi"] = session.get("istek_sayisi", 0) + 1

    if action == "giris":
        name = form.get("isim", [""])[0].strip()[:40]
        if name:
            session["isim"] = name
    elif action == "cikis":
        session.pop("isim", None)
        message = "Çıkış yapıldı."

    visits = cookies.get("ziyaret", "0")
    if visits.isdigit():
        visits = int(visits) + 1
    else:
        visits = 1
    set_cookie("ziyaret", str(visits), f"; Max-Age={YEAR}")

    save_session(sid, session)

if session.get("isim"):
    name = html.escape(session["isim"])
    login = f'<p>Hoş geldin, <b>{name}</b>! <a href="/cookies.py?islem=cikis">Çıkış yap</a></p>'
elif action == "sil":
    login = ""
else:
    login = """<form method="POST" action="/cookies.py?islem=giris">
        <input name="isim" placeholder="İsmin" required><button>Giriş yap</button>
    </form>"""

session_rows = ""
for fname in sorted(os.listdir(SESSION_DIR)):
    other_sid = fname.removesuffix(".json")
    other = load_session(other_sid)
    you = " (sen)" if other_sid == sid else ""
    other_name = html.escape(other.get("isim", "-"))
    session_rows += f"<tr><td><code>{other_sid[:8]}…</code>{you}</td><td>{other_name}</td><td>{other.get('istek_sayisi', 0)}</td></tr>\n"

if message:
    message = f"<p><b>{html.escape(message)}</b></p>"

if raw_cookie:
    cookie_header = html.escape("Cookie: " + raw_cookie)
else:
    cookie_header = "(Cookie header'ı yok: tarayıcının bu sayfaya ait cookie'si yok)"

if set_cookies:
    set_cookie_lines = html.escape("\n".join("Set-Cookie: " + c for c in set_cookies))
else:
    set_cookie_lines = "(bu cevapta Set-Cookie yok)"

if session:
    session_json = html.escape(json.dumps(session, ensure_ascii=False, indent=2))
    session_path = session_file(sid)
else:
    session_json = "(oturum yok)"
    session_path = "-"

visit_count = html.escape(cookies.get("ziyaret", "-"))

print("Content-Type: text/html; charset=UTF-8\r")
for line in set_cookies:
    print(f"Set-Cookie: {line}\r")
print("\r")
print(f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>Cookie ve oturum</title>
</head>
<body>
    <p><a href="/">Ana sayfa</a></p>
    <h1>Cookie ve oturum</h1>
    {message}
    <h2>Ziyaret sayacı (cookie)</h2>
    <p>Bu sayfayı <b>{visit_count}</b> kez açtın. Sayı tarayıcıdaki <code>ziyaret</code> cookie'sinde duruyor.</p>
    <h2>Giriş (session)</h2>
    {login}
    <p>Bu oturumdaki istek sayısı: {session.get("istek_sayisi", 0)}</p>
    <p>Oturum kimliğin (sid): <code>{sid or "-"}</code></p>
    <p>
        <a href="/cookies.py">Yenile</a> ·
        <a href="/cookies.py?islem=sil">Bütün cookie'leri sil</a>
    </p>
    <h2>Başka bir oturuma katıl</h2>
    <p>Başka bir tarayıcıdaki sid'i buraya yapıştır: sunucu o oturumun sahibi olduğunu sanır.</p>
    <form method="POST" action="/cookies.py?islem=katil">
        <input name="sid" size="40" placeholder="32 karakterlik sid" required><button>Katıl</button>
    </form>
    <h2>Sunucudaki oturumlar</h2>
    <table border="1" cellpadding="4">
        <tr><th>sid</th><th>isim</th><th>istek</th></tr>
        {session_rows}
    </table>
    <h2>Cookie paneli</h2>
    <h3>1. Tarayıcının bu istekte gönderdiği <code>Cookie</code> header'ı</h3>
    <pre>{cookie_header}</pre>
    <h3>2. Sunucunun bu cevapta gönderdiği <code>Set-Cookie</code> satırları</h3>
    <pre>{set_cookie_lines}</pre>
    <h3>3. Sunucuda saklanan oturum (session)</h3>
    <p>Dosya: <code>{session_path}</code></p>
    <pre>{session_json}</pre>
</body>
</html>""")
