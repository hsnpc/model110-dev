root=src
dest=obj
sources=$(shell grep -Eo '[A-Za-z0-9_/]+\.cpp' $(root)/core_sources.cmake)
objs=$(patsubst %.cpp,$(dest)/%.o,$(sources))
CXXFLAGS=-I$(root) -std=c++17 -O3 -fno-math-errno -Wall -Wextra -Werror
all: $(dest)/runner $(dest)/core.a
$(dest)/%.o: $(root)/%.cpp
	@mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -MMD -c $< -o $@
$(dest)/core.a: $(objs)
	ar rcs $@ $^
$(dest)/runner: replay.cpp $(dest)/core.a
	$(CXX) $(CXXFLAGS) $^ -o $@
-include $(objs:.o=.d)
