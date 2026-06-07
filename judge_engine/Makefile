CXX = g++
CXXFLAGS = -std=c++17 -O2 -Wall
TARGET = oj_judge
SRCS = main.cpp judge.cpp compiler.cpp executor.cpp differ.cpp
OBJS = $(SRCS:.cpp=.o)

all: $(TARGET)
$(TARGET): $(OBJS)
	$(CXX) $(CXXFLAGS) -o $@ $^
%.o: %.cpp
	$(CXX) $(CXXFLAGS) -c $< -o $@
clean:
	rm -f $(OBJS) $(TARGET)
install: $(TARGET)
	cp $(TARGET) ../$(TARGET)
.PHONY: all clean install
