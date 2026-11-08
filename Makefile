NAME=webserv

CXX = c++
CXXFLAGS = -std=c++98 -Wall -Wextra -Werror -g

CORE_SRC = src/core/LocationParser.cpp src/core/ServerParser.cpp src/core/Mime.cpp src/core/Utils.cpp
EVENT_SRC = src/event/ServerManager.cpp src/event/Client.cpp
HTTP_SRC = src/http/HttpParser.cpp src/http/HttpResponse.cpp src/http/RequestHandler.cpp
MODULES_SRC = src/http/modules/ResponseHandler.cpp

SRC = main.cpp $(CORE_SRC) $(EVENT_SRC) $(HTTP_SRC) $(MODULES_SRC)
OBJS = $(SRC:.cpp=.o)

all: $(NAME)

$(NAME): $(OBJS)
	$(CXX) -o $(NAME) $(CXXFLAGS) $(OBJS)

run: $(NAME)
	clear
	./$(NAME) conf/default.conf

leak:
	valgrind ./$(NAME) conf/default.conf

clean:
	rm -rf $(OBJS)

fclean: clean
	rm -rf $(NAME)

re: fclean all

.PHONY: all run leak clean fclean re
