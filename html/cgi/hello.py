#!/usr/bin/env python3
import os, sys

print("Content-Type: text/html")
print()

if os.environ.get("REQUEST_METHOD") == "POST":
    length = int(os.environ.get("CONTENT_LENGTH", "0"))
    body = sys.stdin.read(length)
    name = body.split("=", 1)[-1]
    print("<h1>Merhaba " + name + "</h1>")
else:
    print('<form method="POST" action="/cgi/hello.py">')
    print('<input name="name">')
    print('<button>Gonder</button>')
    print('</form>')
