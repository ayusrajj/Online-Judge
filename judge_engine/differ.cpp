#include "differ.hpp"
#include <sstream>

std::string Differ::normalize(const std::string& s) {
    std::istringstream stream(s);
    std::string line, result;
    while (std::getline(stream, line)) {
        while (!line.empty() && (line.back()==' '||line.back()=='\t'||line.back()=='\r'))
            line.pop_back();
        if (!line.empty() || !result.empty()) {
            if (!result.empty()) result += '\n';
            result += line;
        }
    }
    while (!result.empty() && result.back()=='\n') result.pop_back();
    return result;
}

bool Differ::compare(const std::string& actual, const std::string& expected) {
    return normalize(actual) == normalize(expected);
}
