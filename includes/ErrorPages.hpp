#ifndef ERROR_PAGES_HPP
#define ERROR_PAGES_HPP

#include "Config.hpp"
#include "HttpResponse.hpp"

// B saglar, A ve B cagirir.
class ErrorPages {
public:
    static HttpResponse build(int status, const ServerConfig& server);
};

#endif
