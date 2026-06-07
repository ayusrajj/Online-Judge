#pragma once
#include <string>

struct ExecutionResult {
    int exit_code      = 0;
    int signal_num     = 0;
    bool timed_out     = false;
    long runtime_ms    = 0;
    long memory_kb     = 0;
    std::string stdout_output;
    std::string stderr_output;
};

class Executor {
public:
    ExecutionResult execute(const std::string& binary_path,
                            const std::string& input_file,
                            const std::string& stdout_file,
                            const std::string& stderr_file,
                            int time_limit_ms,
                            int memory_limit_kb);
};
