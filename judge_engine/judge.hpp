#pragma once
#include "verdict.hpp"
#include <string>
#include <vector>

struct TestCaseResult {
    int test_id;
    Verdict verdict;
    long runtime_ms;
    long memory_kb;
};

struct JudgeResult {
    Verdict overall_verdict;
    long max_runtime_ms;
    long max_memory_kb;
    std::string compile_error;
    std::vector<TestCaseResult> test_results;
};

class Judge {
public:
    JudgeResult evaluate(const std::string& source_file,
                         const std::string& test_dir,
                         int time_limit_ms,
                         int memory_limit_kb,
                         const std::string& language = "cpp");
private:
    Verdict map_verdict(int exit_code, int signal_num, bool timed_out,
                        long memory_kb, int memory_limit_kb, bool output_matches);
    std::vector<std::pair<std::string,std::string>> discover_test_cases(const std::string& dir);
};
