// B3 oyun alani (upload / DELETE). Test degil: istegi elle doldur,
// ciplak cevabi ekranda gor.
//   make deneme3
//
// Her calistirmada html/upload/ icerigi sifirlanir, yoksa DELETE denemeleri
// ikinci calistirmada 404 doner ve kod bozuk sanilir.

#include <iostream>
#include <fstream>
#include <sys/stat.h>
#include <cstdio>
#include "RequestHandler.hpp"

static ServerConfig makeServer()
{
	ServerConfig srv;
	srv.root = "html";
	srv.index = "index.html";
	srv.client_max_body_size = 1000000;
	srv.error_pages[404] = "/errors/404.html";
	srv.error_pages[403] = "/errors/403.html";

	LocationConfig root;
	root.path = "/";
	root.root = "html";
	root.index = "index.html";
	root.autoindex = true;
	root.client_max_body_size = 1000000;
	root.redirect_code = 0;
	root.allowed_methods.push_back("GET");
	srv.locations.push_back(root);

	// Upload alani: uc metoda da izinli, kucuk body siniri.
	LocationConfig upload = root;
	upload.path = "/upload";
	upload.root = "html/upload";
	upload.upload_store = "html/upload/klasor";
	upload.allowed_methods.clear();
	upload.allowed_methods.push_back("GET");
	upload.allowed_methods.push_back("POST");
	upload.allowed_methods.push_back("DELETE");
	upload.client_max_body_size = 100;
	srv.locations.push_back(upload);

	return srv;
}

// Her calistirmada temiz baslangic
static void resetFixtures()
{
	mkdir("html/upload", 0755);
	std::ofstream("html/upload/silinecek.txt").put('x');
	std::ofstream("html/upload/ikinci.txt").put('y');
	mkdir("html/upload/klasor", 0755);
}

static void run(const ServerConfig& srv, const HttpRequest& req)
{
	RequestHandler handler(srv);
	Step step = handler.handle(req);

	std::cout << "\n>>> " << req.method << " " << req.path;
	if (!req.body.empty())
		std::cout << "   (body " << req.body.size() << " byte)";
	std::cout << "\n";

	if (step.kind == Step::WAIT)
	{
		std::cout << "(WAIT, " << step.watch.size() << " fd)\n";
		return;
	}
	std::cout << step.response.serialize() << "\n";
}

int main()
{
	resetFixtures();
	ServerConfig srv = makeServer();

	HttpRequest req;
	req.version = "HTTP/1.1";
	req.headers["host"] = "localhost";
	req.remote_addr = "127.0.0.1";
	req.server_port = 8080;

	// --- POST: duz govde (curl --data-binary gibi) ---
	// Dosya adi URL'den geliyor: html/upload/yeni.txt olusmali, 201 donmeli.
	req.method = "POST";
	req.path = "/upload/yeni31.txt";
	req.headers["content-type"] = "text/plain";
	req.body = "merhaba dunya\n";
	run(srv, req);

	// --- POST: multipart/form-data (tarayici formu) ---
	// Iki parca: bir metin alani, bir dosya. Dosya adi filename'den geliyor.
	// req.method = "POST";
	// req.path = "/upload";
	// req.headers["content-type"] = "multipart/form-data; boundary=----SINIR123";
	// req.body =
	// 	"------SINIR123\r\n"
	// 	"Content-Disposition: form-data; name=\"aciklama\"\r\n"
	// 	"\r\n"
	// 	"kedi resmi\r\n"
	// 	"------SINIR123\r\n"
	// 	"Content-Disposition: form-data; name=\"dosya\"; filename=\"kedi.txt\"\r\n"
	// 	"Content-Type: text/plain\r\n"
	// 	"\r\n"
	// 	"ham dosya icerigi\r\n"
	// 	"------SINIR123--\r\n";
	// run(srv, req);

	// --- POST: filename icinde yol kacisi (reddedilmeli) ---
	// req.method = "POST";
	// req.path = "/upload";
	// req.headers["content-type"] = "multipart/form-data; boundary=----SINIR123";
	// req.body =
	// 	"------SINIR123\r\n"
	// 	"Content-Disposition: form-data; name=\"dosya\"; filename=\"../../kacti.txt\"\r\n"
	// 	"\r\n"
	// 	"buraya yazilmamali\r\n"
	// 	"------SINIR123--\r\n";
	// run(srv, req);

	// --- POST: body siniri asiliyor (location siniri 100 byte) ---
	// Not: 413'u A uretiyor; burada bodyLimit()'in dogru sayiyi verdigini gor.
	// RequestHandler h(srv);
	// std::cout << "bodyLimit(/upload/x) = " << h.bodyLimit(req) << "\n";

	// --- DELETE: var olan dosya -> 204, govdesiz ---
	// req.method = "DELETE";
	// req.path = "/upload/silinecek.txt";
	// req.headers.erase("content-type");
	// req.body = "";
	// run(srv, req);

	// --- DELETE: ayni istek ikinci kez -> 404 ---
	// req.method = "DELETE";
	// req.path = "/upload/silinecek.txt";
	// req.body = "";
	// run(srv, req);

	// --- DELETE: dizin -> 409 mu, 403 mu? karar senin ---
	// req.method = "DELETE";
	// req.path = "/upload/klasor/";
	// req.body = "";
	// run(srv, req);

	// --- DELETE: izin verilmeyen location (/ sadece GET) -> 405 ---
	// req.method = "DELETE";
	// req.path = "/index.html";
	// req.body = "";
	// run(srv, req);

	return 0;
}
