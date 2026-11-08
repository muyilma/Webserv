*This project has been created as part of the 42 curriculum by iarslan, musyilma.*

# webserv

## Description

webserv is an HTTP/1.1 server written in C++98. It reads an NGINX-like configuration
file and serves static websites, file uploads and CGI scripts.

- One `epoll` event loop drives every socket and CGI pipe; all of them are non-blocking.
- Several servers can listen on different interfaces and ports at the same time.
- Supported methods: `GET`, `POST` and `DELETE`. Unknown methods get an error response
  instead of crashing the server.
- Per-route settings: allowed methods, root directory, index file, directory listing
  (autoindex), redirection, upload directory and request body size limit.
- Default and custom error pages.
- CGI by file extension (Python, PHP and C in the default configuration). The script runs
  in its own directory, gets the request body on stdin, and is stopped with `504` if it
  never finishes.
- Bonus: cookies and sessions, and more than one CGI type.

The `html/` directory is a small demo site that shows each feature in the browser.

## Instructions

### Requirements

A C++ compiler (`c++`) and `make`. The demo site also uses `python3`, `php-cgi`, `gcc`
and `g++`.

### Build

```sh
make        # builds ./webserv
make clean  # removes object files
make fclean # removes object files and the binary
make re     # rebuilds from scratch
```

### Run

```sh
./webserv                     # uses conf/default.conf
./webserv path/to/file.conf   # uses the given configuration file
```

Stop the server with `Ctrl+C`.

### Default configuration

`conf/default.conf` starts two servers:

| Address | Content |
|---|---|
| http://127.0.0.1:4242 | Demo site in `html/` |
| http://127.0.0.1:4243 | Second site in `html/site2/` |

Routes on port 4242:

| Route | What it shows |
|---|---|
| `/` | Static files, `index.html`, CGI for `.py`, `.php` and `.c`, custom 404 page |
| `/uploads` | `GET`, `POST` (upload) and `DELETE`, directory listing |
| `/limit` | `POST` only, body limit of 100 bytes (`413` when larger) |
| `/forbidden` | `DELETE` allowed but no upload directory (`403`) |
| `/old` | `301` redirect to `/` |

### Demo site pages

| Page | Feature |
|---|---|
| `/calc.py`, `/calc.php` | The same calculator in Python and PHP (CGI with `GET`) |
| `/compiler.py` | Compiles and runs C/C++ code sent in the `POST` body |
| `/cookies.py` | Visit counter in a cookie, login stored in a server-side session |
| `/cgi/cwd.py` | CGI reads `data.txt` next to it with a relative path |
| `/status.html` | Requests that return 200, 201, 301, 403, 404, 405, 413, 502 and 504 |
| `/broken.py`, `/infinite.py` | Broken CGI (`502`) and never-ending CGI (`504`) |

Examples with `curl`:

```sh
curl -i http://127.0.0.1:4242/
curl -i -X POST --data-binary 'hello' http://127.0.0.1:4242/uploads/hello.txt
curl -i http://127.0.0.1:4242/uploads/hello.txt
curl -i -X DELETE http://127.0.0.1:4242/uploads/hello.txt
curl -i -X POST -H "Content-Type: plain/text" --data "short body" http://127.0.0.1:4242/limit
curl -i -X FOO http://127.0.0.1:4242/
```

## Resources

### HTTP and CGI

- RFC 9110 – HTTP Semantics: https://www.rfc-editor.org/rfc/rfc9110
- RFC 7230 and RFC 7231 – HTTP/1.1 message syntax, methods and status codes
- RFC 1945 – HTTP/1.0
- RFC 3875 – The Common Gateway Interface (CGI) 1.1: https://www.rfc-editor.org/rfc/rfc3875
- MDN HTTP status codes: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status
- NGINX documentation, used to compare behaviour: https://nginx.org/en/docs/
- Linux man pages: `epoll(7)`, `socket(2)`, `accept(2)`, `fork(2)`, `execve(2)`, `pipe(2)`, `dup2(2)`

### Source code we read to understand how other servers work

- mini_httpd: https://acme.com/software/mini_httpd/
- thttpd: https://github.com/wlangstroth/thttpd
- NGINX static module: https://github.com/nginx/nginx
- lighttpd: https://github.com/lighttpd/lighttpd1.4
- civetweb: https://github.com/civetweb/civetweb
- cpp-httplib: https://github.com/yhirose/cpp-httplib
- tinyhttpd and Python's `http.server` CGI handler

### How AI was used

We used AI in two places:

- **Planning:** while designing the overall structure of the project, to discuss the
  architecture (configuration parsing, event loop, request handling, CGI).
- **Demo site (`html/`):** to help write the HTML pages and the CGI scripts in it
  (`cookies.py`, `compiler.py`, `calc.py`, `calc.php`, `cwd.py` and the others).
