#include "RequestHandler.hpp"
#include "Config.hpp"
#include "HttpResponse.hpp"
#include "ResponseHandler.hpp"
#include "Utils.hpp"
#include <cstddef>
#include <map>
#include <vector>
#include <cstdio>
#include <dirent.h>
#include <fstream>
#include <sys/epoll.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <dirent.h>
#include <cstdio>


RequestHandler::RequestHandler(const ServerConfig& server) : server(&server)
{
}

RequestHandler::RequestHandler(const RequestHandler& other)
{
    *this = other;
}

RequestHandler& RequestHandler::operator=(const RequestHandler& other)
{
    if (this != &other)
    {

    }

    return *this;
}

RequestHandler::~RequestHandler()
{
}


const LocationConfig* RequestHandler::findLocation(const std::string& path)
{
	const LocationConfig* best = NULL;
	for(size_t i = 0 ; i < server->locations.size(); i++)
	{
		const LocationConfig &loc = server->locations[i];
		bool pathMatch = path.compare(0, loc.path.size(), loc.path) == 0;
		bool pathBoundary = loc.path == "/" || path.size() == loc.path.size()
			|| (!loc.path.empty() && loc.path[loc.path.size() - 1] == '/')
			|| (path.size() > loc.path.size() && path[loc.path.size()] == '/');
		if (pathMatch && pathBoundary)
		{
			if(best == NULL || loc.path.size() >= best->path.size())
				best = &loc;
		}
	}
	return best;
}

bool RequestHandler::normalizePath(const std::string& path, std::string& out)
{
	if (path.empty() || path[0] != '/')
		return false;
	if (path.find('\0') != std::string::npos)
		return false;

	std::vector<std::string> parts;
	size_t i = 0;
	while (i < path.size())
	{
		size_t j = path.find('/', i);
		if (j == std::string::npos)
			j = path.size();

		std::string part = path.substr(i, j - i);
		if (part == "..")
		{
			if (parts.empty())
				return false;
			parts.erase(parts.end() - 1);
		}
		else if (!part.empty() && part != ".")
			parts.push_back(part);
		i = j + 1;
	}

	out = "/";
	for (size_t k = 0; k < parts.size(); k++)
	{
		out += parts[k];
		if (k + 1 < parts.size())
			out += "/";
	}
	return true;
}

std::string RequestHandler::resolveDiskPath(const LocationConfig& loc, const std::string& path)
{
	std::string rest = path.substr(loc.path.size());
	std::string root = loc.root;

	if (root.empty())
		root = server->root;
	if (!root.empty() && root[root.size() - 1] == '/')
		root.erase(root.size() - 1);
	if (rest.empty() || rest[0] != '/')
		rest = "/" + rest;

	return root + rest;
}

std::string RequestHandler::resolveUploadPath(const LocationConfig& loc, const std::string& path)
{
	std::string root = loc.upload_store;
	if (!root.empty() && root[root.size() - 1] == '/')
		root.erase(root.size() - 1);
	std::string rest = path.substr(loc.path.size());
	if (rest.empty() || rest[0] != '/')
		rest = "/" + rest;
	return root + rest;
}

static std::map<std::string, std::string> buildCgiEnv(const HttpRequest& req,
	const LocationConfig& loc, const ServerConfig& srv, const std::string& scriptPath)
{
	std::map<std::string, std::string> env;
	env["REQUEST_METHOD"] = req.method;
	env["SCRIPT_NAME"] = req.path;
	env["SCRIPT_FILENAME"] = scriptPath;
	env["PATH_INFO"] = "";
	env["PATH_TRANSLATED"] = "";
	env["QUERY_STRING"] = req.query;

	std::map<std::string, std::string>::const_iterator it = req.headers.find("Content-Type");
	if (it != req.headers.end())
		env["CONTENT_TYPE"] = it->second;
	else
		env["CONTENT_TYPE"] = "";

	env["CONTENT_LENGTH"] = utils::toString(req.body.size());
	env["SERVER_NAME"] = srv.server_name;
	env["SERVER_PORT"] = utils::toString(static_cast<size_t>(req.server_port));
	env["REMOTE_ADDR"] = req.remote_addr;

	it = req.headers.find("User-Agent");
	if (it != req.headers.end())
		env["HTTP_USER_AGENT"] = it->second;

	it = req.headers.find("Host");
	if (it != req.headers.end())
		env["HTTP_HOST"] = it->second;

	(void)loc;
	return env;
}

size_t RequestHandler::bodyLimit(const HttpRequest &req)
{
	const LocationConfig *loc = findLocation(req.path);
	if(loc == NULL)
		return server->client_max_body_size;
	return loc->client_max_body_size;
}

HttpResponse RequestHandler::error(int status, const ServerConfig *server)
{
	HttpResponse x;

	std::map<int, std::string>::const_iterator it = server->error_pages.find(status);
	if (it == server->error_pages.end())
		return utils::defaultErrorPage(status);

	std::string path = server->root + it->second;
	std::ifstream file(path.c_str());

	if (!file.is_open())
		return utils::defaultErrorPage(status);

	std::istreambuf_iterator<char> first(file);
	std::istreambuf_iterator<char> last;
	//For performance i use iterators while loop is so slow for these interections
	// 
	x.body.assign(first, last);

	x.status = status;
	x.headers["Content-Type"] = "text/html; charset=UTF-8";
	return x;
}


Step RequestHandler::handle(const HttpRequest &req)
{
	std::string path;
	if (!normalizePath(req.path, path))
	{
		Step x;
		x.kind = Step::RESPOND;
		x.response = error(400,server);
		return x;
	}

	const LocationConfig *best = findLocation(path);

	if(best == NULL)
	{
		//TODO conf has no location so maybe use Default Settings?
		struct Step x = Step();
		x.kind = Step::RESPOND;
		x.response = error(404,server);
		return x;
	}

	bool allowed = false;

	for(size_t i = 0 ; i < best->allowed_methods.size(); i++)
	{
		if(best->allowed_methods[i].compare(req.method) == 0)
		{
			allowed = true;
			break;
		}
	}

	if (allowed == false)
	{
	    std::string allow;
	    for (size_t i = 0; i < best->allowed_methods.size(); i++)
	    {
	        if (i > 0)
	            allow += ", ";
	        allow += best->allowed_methods[i];
	    }

	    Step x;
	    x.kind = Step::RESPOND;
	    x.response = error(405,server);
	    x.response.headers["Allow"] = allow;
	    return x;
	}

	if(best->redirect_code != 0)
	{
		struct Step x = Step();
		x.kind = Step::RESPOND;
		x.response = ResponseHandler::redirect_handler(best->redirect_code,best->redirect_target);
		return x;
	}

	std::string ext = utils::getExtension(path);
	std::map<std::string, std::string>::const_iterator cgi_it = best->cgi_pass.find(ext);
	if(cgi_it != best->cgi_pass.end() && !cgi_it->second.empty())
	{
		struct Step x = Step();
		std::string scriptPath = resolveDiskPath(*best, path);
		std::map<std::string, std::string> env_variables = buildCgiEnv(req, *best, *server, scriptPath);
		int output_pipe[2];
		int input_pipe[2];
		if(pipe(output_pipe) == -1 || pipe(input_pipe) == -1)
		{
			x.kind = Step::RESPOND;
			x.response = error(500, server);
			return x;
		}	
		int id = fork();
		if(id == -1)
		{
			x.kind = Step::RESPOND;
			x.response = error(500, server);
			return x;
		}
		else if(id == 0)
		{
			close(output_pipe[0]); //child will not read so close it !!!
			close(input_pipe[1]); //child will not write anything so close it!!
		 	ResponseHandler::handle_cgi_child(output_pipe[1], input_pipe[0], env_variables, cgi_it->second);
		}
		else //parent processs
		{
			close(output_pipe[1]); //parent will not write anything so close it!!
			close(input_pipe[0]); //parent will not read anything so close it!!
			write(input_pipe[1], req.body.c_str(), req.body.size()); // parent will write the body to input pipe
			close(input_pipe[1]);
			struct WatchFd y = WatchFd();
			fcntl(output_pipe[0],F_SETFL, O_NONBLOCK); //nonblocking
			y.fd = output_pipe[0];
			y.events = EPOLLIN;
			x.watch.push_back(y); 
			x.kind = Step::WAIT;
		}
		return x;
	}
	else {
		std::string diskPath;
		//POST ve DELETE ayni klasorle calisir: hedefi tek yerde hesapla
		if ((req.method == "DELETE" || req.method == "POST") && !best->upload_store.empty())
			diskPath = resolveUploadPath(*best, path);
		else
			diskPath = resolveDiskPath(*best, path); // its final version of path root + req
		struct Step x = Step();
		x.kind = Step::RESPOND;
		x.response = ResponseHandler::handle(diskPath, path, req, *best, *server);
		return x;
	}
}


Step RequestHandler::onReady(int fd, short revents)
{
	
}
