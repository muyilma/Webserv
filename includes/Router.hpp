#ifndef ROUTER_HPP
#define ROUTER_HPP

#include <cstddef>
#include <string>
#include "Config.hpp"

// B saglar, A cagirir (header'lar bitince body siniri icin).
class Router {
public:
    // Eslesme yoksa NULL.
    static const LocationConfig* matchLocation(const ServerConfig& server, const std::string& path);
    static size_t effectiveBodyLimit(const ServerConfig& server, const LocationConfig* loc);
};

#endif
