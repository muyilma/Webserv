#ifndef EXECUTOR_HPP
#define EXECUTOR_HPP

#include "HttpRequest.hpp"
#include "Config.hpp"
#include "ExecResult.hpp"

// B saglar, A cagirir.
class Executor {
public:
    static ExecResult execute(const HttpRequest& req, const ServerConfig& server);
};

#endif
