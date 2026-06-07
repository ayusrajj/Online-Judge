#pragma once
#include <string>

class Differ {
public:
    bool compare(const std::string& actual, const std::string& expected);
private:
    std::string normalize(const std::string& s);
};
