#!/usr/bin/env python3
import html
import os
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs

DEFAULT_CODE = """#include <stdio.h>

int main(void)
{
    printf("Merhaba, webserv!\\n");
    return 0;
}
"""
RUN_TIMEOUT = 5
OUTPUT_LIMIT = 20000
ENV = {"PATH": "/usr/bin:/bin"}


def compile_and_run(lang, code):
    work = tempfile.mkdtemp(prefix="compiler_")
    try:
        if lang == "cpp":
            compiler = "g++"
            source = os.path.join(work, "main.cpp")
        else:
            compiler = "gcc"
            source = os.path.join(work, "main.c")
        binary = os.path.join(work, "prog")

        with open(source, "w") as f:
            f.write(code)

        build = subprocess.run([compiler, "-Wall", "-Wextra", "-o", binary, source],
                               capture_output=True, text=True, env=ENV, timeout=30)
        output = build.stderr.replace(work + "/", "")
        if build.returncode != 0:
            return output

        try:
            run = subprocess.run([binary], capture_output=True, text=True,
                                 env=ENV, cwd=work, timeout=RUN_TIMEOUT)
        except subprocess.TimeoutExpired:
            return output + f"The program did not finish in {RUN_TIMEOUT} seconds and was stopped."
        return output + run.stdout + run.stderr
    finally:
        shutil.rmtree(work, ignore_errors=True)


lang = "c"
code = DEFAULT_CODE
output = ""

if os.environ.get("REQUEST_METHOD") == "POST":
    form = parse_qs(sys.stdin.read(), keep_blank_values=True)
    lang = form.get("lang", ["c"])[0]
    code = form.get("code", [""])[0]
    output = compile_and_run(lang, code)[:OUTPUT_LIMIT]

c_selected = " selected" if lang == "c" else ""
cpp_selected = " selected" if lang == "cpp" else ""

print("Content-Type: text/html; charset=UTF-8\r")
print("\r")
print(f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>C/C++ compiler</title>
</head>
<body>
    <p><a href="/">Home</a></p>
    <h1>C/C++ compiler</h1>
    <form method="POST" action="/compiler.py">
        <select name="lang">
            <option value="c"{c_selected}>C (gcc)</option>
            <option value="cpp"{cpp_selected}>C++ (g++)</option>
        </select><br>
        <textarea name="code" rows="20" cols="100" spellcheck="false">{html.escape(code)}</textarea><br>
        <button>Compile and run</button>
    </form>
    <h2>Output</h2>
    <pre>{html.escape(output)}</pre>
</body>
</html>""")
