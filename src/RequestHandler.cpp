#include "RequestHandler.hpp"
#include "Config.hpp"
#include <cstddef>

RequestHandler::RequestHandler(const ServerConfig& server)
{
	this->server = server;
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

Step RequestHandler::handle(const HttpRequest &req)
{
	LocationConfig* best = NULL;
	for(size_t i = 0 ; i < server.locations.size(); i++)
	{
		LocationConfig &loc = server.locations[i];
		if (req.path.compare(loc.path) == 0)
		{
			if(loc.path.size() >= best->path.size())
				best = &loc;
		}
	}
	
	for(size_t i = 0 ; i < best->allowed_methods.size(); i++)
	{
		if(!(best->allowed_methods[i].compare(req.method)))
		{
			struct Step x = Step();
			x.kind = Step::RESPOND;
			x.response = error(405);
			return x;
		}
		else {
			struct Step x = Step();
			x.kind = Step::RESPOND;
			//TODO 
			return x;
		}
		//TODO check SECURITY /a.png/passwd !! (example)
	}

}