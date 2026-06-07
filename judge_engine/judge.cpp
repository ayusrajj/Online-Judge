#include "judge.hpp"
#include "compiler.hpp"
#include "executor.hpp"
#include "differ.hpp"
#include <filesystem>
#include <algorithm>
#include <fstream>
#include <sstream>
#include <sys/stat.h>
#include <unistd.h>
#include <signal.h> 

namespace fs = std::filesystem;

std::vector<std::pair<std::string,std::string>>
Judge::discover_test_cases(const std::string& dir) {
    std::vector<std::pair<std::string,std::string>> cases;
    for (int i = 1; ; i++) {
        std::string inf  = dir + "/" + std::to_string(i) + ".in";
        std::string outf = dir + "/" + std::to_string(i) + ".out";
        if (fs::exists(inf) && fs::exists(outf)) cases.push_back({inf, outf});
        else break;
    }
    return cases;
}

Verdict Judge::map_verdict(int exit_code, int signal_num, bool timed_out,
                           long memory_kb, int memory_limit_kb, bool output_matches) {
    if (timed_out || signal_num == SIGXCPU) return Verdict::TLE;
    if (signal_num == SIGKILL && memory_kb >= (long)memory_limit_kb * 9 / 10) return Verdict::MLE;
    if (memory_kb > memory_limit_kb) return Verdict::MLE;
    if (signal_num != 0) return Verdict::RE;
    if (exit_code != 0) return Verdict::RE;
    if (output_matches) return Verdict::AC;
    return Verdict::WA;
}

JudgeResult Judge::evaluate(const std::string& source_file,
                            const std::string& test_dir,
                            int time_limit_ms,
                            int memory_limit_kb,
                            const std::string& language) {
    JudgeResult jr;
    jr.overall_verdict = Verdict::IE;
    jr.max_runtime_ms = 0;
    jr.max_memory_kb = 0;

    fs::path src_path(source_file);
    std::string work_dir = src_path.parent_path().string();
    std::string binary = work_dir + "/solution_bin";

    if (language == "cpp" || language == "java") {
        Compiler compiler;
        auto cr = compiler.compile(source_file, binary, language);
        if (!cr.success) {
            jr.overall_verdict = Verdict::CE;
            jr.compile_error = cr.error_message;
            return jr;
        }
    } else if (language == "python") {
        binary = source_file;
    }

    auto test_cases = discover_test_cases(test_dir);
    if (test_cases.empty()) {
        jr.overall_verdict = Verdict::IE;
        jr.compile_error = "No test cases found";
        return jr;
    }

    Executor executor;
    Differ differ;
    jr.overall_verdict = Verdict::AC;

    for (size_t i = 0; i < test_cases.size(); i++) {
        const auto& [in_file, expected_file] = test_cases[i];
        std::string stdout_f = work_dir + "/tc_" + std::to_string(i+1) + "_out.txt";
        std::string stderr_f = work_dir + "/tc_" + std::to_string(i+1) + "_err.txt";

        std::string exec_bin = binary;
        if (language == "python") {
            std::string wrapper = work_dir + "/run_py.sh";
            std::ofstream wf(wrapper);
            wf << "#!/bin/bash\npython3 " << source_file << "\n";
            wf.close();
            chmod(wrapper.c_str(), 0755);
            exec_bin = wrapper;
        }

        auto er = executor.execute(exec_bin, in_file, stdout_f, stderr_f,
                                   time_limit_ms, memory_limit_kb);

        std::ifstream ef(expected_file);
        std::ostringstream oss;
        oss << ef.rdbuf();
        std::string expected_output = oss.str();

        bool matches = differ.compare(er.stdout_output, expected_output);
        Verdict tc_v = map_verdict(er.exit_code, er.signal_num, er.timed_out,
                                   er.memory_kb, memory_limit_kb, matches);

        TestCaseResult tcr;
        tcr.test_id = (int)(i + 1);
        tcr.verdict = tc_v;
        tcr.runtime_ms = er.runtime_ms;
        tcr.memory_kb = er.memory_kb;
        jr.test_results.push_back(tcr);
        jr.max_runtime_ms = std::max(jr.max_runtime_ms, er.runtime_ms);
        jr.max_memory_kb = std::max(jr.max_memory_kb, er.memory_kb);
        if (tc_v != Verdict::AC && jr.overall_verdict == Verdict::AC) jr.overall_verdict = tc_v;
        unlink(stdout_f.c_str());
        unlink(stderr_f.c_str());
    }
    if (language != "python") unlink(binary.c_str());
    return jr;
}
