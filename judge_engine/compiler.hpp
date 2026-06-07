#pragma once
#include <string>

struct CompileResult {
    bool success;
    std::string error_message;
    std::string output_binary;
};

class Compiler {
public:
    CompileResult compile(const std::string& source_file,
                          const std::string& output_binary,
                          const std::string& language = "cpp",
                          int timeout_sec = 10);
};
