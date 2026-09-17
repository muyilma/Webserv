#ifndef CGI_PROCESS_HPP
#define CGI_PROCESS_HPP

#include "HttpResponse.hpp"

// B saglar. A pointer'i tutar, olaylari bildirir ve delete eder.
// Private uyeler ve CGI'yi baslatan fonksiyonlar B'ye aittir.
class CgiProcess {
public:
    ~CgiProcess();

    int  getWriteFd() const;
    int  getReadFd() const;

    bool onWritable();
    bool onReadable();
    bool isFinished();

    HttpResponse toResponse() const;
};

#endif
