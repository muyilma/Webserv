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

env = os.environ
query = parse_qs(env.get("QUERY_STRING", ""))
action = query.get("islem", [""])[0]
form = parse_qs(sys.stdin.buffer.read().decode("utf-8", "replace")) if env.get("REQUEST_METHOD") == "POST" else {}

raw_cookie = env.get("HTTP_COOKIE", "")
cookies = {}
for part in raw_cookie.split(";"):
    if "=" in part:
        name, value = part.strip().split("=", 1)
        cookies[name] = value

set_cookies = []
message = ""


def set_cookie(name, value, extra=""):
    set_cookies.append("%s=%s; Path=/%s" % (name, value, extra))
    cookies[name] = value


def delete_cookie(name):
    set_cookies.append("%s=; Path=/; Max-Age=0" % name)
    cookies.pop(name, None)


def session_file(sid):
    return os.path.join(SESSION_DIR, sid + ".json")


os.makedirs(SESSION_DIR, exist_ok=True)
sid = cookies.get("sid", "")
if not re.fullmatch(r"[0-9a-f]{32}", sid) or not os.path.exists(session_file(sid)):
    sid = ""
session = {}
if sid:
    with open(session_file(sid)) as f:
        session = json.load(f)

if action == "sil":
    for name in list(cookies):
        delete_cookie(name)
    if sid:
        os.remove(session_file(sid))
    sid, session = "", {}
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
            message = "Giriş yapıldı. İsim cookie'de değil, sunucudaki oturumda saklanıyor."
    elif action == "cikis":
        session.pop("isim", None)
        message = "Çıkış yapıldı."

    visits = cookies.get("ziyaret", "0")
    set_cookie("ziyaret", str(int(visits) + 1 if visits.isdigit() else 1), "; Max-Age=%d" % YEAR)

    with open(session_file(sid), "w") as f:
        json.dump(session, f)


name = session.get("isim", "")

if name:
    login = '<p>Hoş geldin, <b>%s</b>! <a href="/cookies.py?islem=cikis">Çıkış yap</a></p>' % html.escape(name)
elif action != "sil":
    login = """<form method="POST" action="/cookies.py?islem=giris">
                <input name="isim" placeholder="İsmin" required><button>Giriş yap</button>
            </form>"""
else:
    login = ""

headers = ["Content-Type: text/html; charset=UTF-8"] + ["Set-Cookie: " + c for c in set_cookies]
print("\r\n".join(headers) + "\r\n\r\n", end="")
print("""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>Cookie ve oturum</title>
</head>
<body>
    <p><a href="/">Ana sayfa</a></p>
    <h1>Cookie ve oturum</h1>
    %s
    <h2>Ziyaret sayacı (cookie)</h2>
    <p>Bu sayfayı <b>%s</b> kez açtın. Sayı tarayıcıdaki <code>ziyaret</code> cookie'sinde duruyor.</p>
    <h2>Giriş (session)</h2>
    %s
    <p>Bu oturumdaki istek sayısı: %d</p>
    <p>
        <a href="/cookies.py">Yenile</a> ·
        <a href="/cookies.py?islem=sil">Bütün cookie'leri sil</a>
    </p>
    <h2>Cookie paneli</h2>
    <h3>1. Tarayıcının bu istekte gönderdiği <code>Cookie</code> header'ı</h3>
    <pre>%s</pre>
    <h3>2. Sunucunun bu cevapta gönderdiği <code>Set-Cookie</code> satırları</h3>
    <pre>%s</pre>
    <h3>3. Sunucuda saklanan oturum (session)</h3>
    <pre>%s</pre>
</body>
</html>""" % (
    "<p><b>%s</b></p>" % html.escape(message) if message else "",
    html.escape(cookies.get("ziyaret", "-")),
    login,
    session.get("istek_sayisi", 0),
    html.escape("Cookie: " + raw_cookie if raw_cookie else "(Cookie header'ı yok: tarayıcının bu siteye ait cookie'si yok)"),
    html.escape("\n".join("Set-Cookie: " + c for c in set_cookies) or "(bu cevapta Set-Cookie yok)"),
    html.escape(json.dumps(session, ensure_ascii=False, indent=2) if session else "(oturum yok)"),
))
