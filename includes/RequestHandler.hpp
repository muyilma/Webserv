#ifndef REQUEST_HANDLER_HPP
#define REQUEST_HANDLER_HPP

#include <cstddef>
#include <vector>
#include "Config.hpp"
#include "HttpRequest.hpp"
#include "HttpResponse.hpp"

struct WatchFd { //CGI
    int   fd;
    short events;
};

struct Step {
	
    enum Kind {
        RESPOND,
        WAIT
    };

    Kind                 kind;
    HttpResponse         response;
    std::vector<WatchFd> watch;
};

class RequestHandler {

private:

	ServerConfig server;
	RequestHandler(const RequestHandler& other);
	RequestHandler& operator=(const RequestHandler& other);
	
public:
	
    RequestHandler(const ServerConfig& server);
    ~RequestHandler();
    size_t       bodyLimit(const HttpRequest& req);
    Step         handle(const HttpRequest& req);
    Step         onReady(int fd, short revents); //b4
    HttpResponse error(int status);

};

#endif
