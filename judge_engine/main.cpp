#include "judge.hpp"
#include <iostream>
#include <string>
#include <cstdlib>

void print_json(const JudgeResult& jr) {
    auto esc = [](const std::string& s) -> std::string {
        std::string out;
        for (char c : s) {
            switch (c) {
                case '"':  out += "\\\""; break;
                case '\\': out += "\\\\"; break;
                case '\n': out += "\\n";  break;
                case '\r': out += "\\r";  break;
                case '\t': out += "\\t";  break;
                default:   out += c;
            }
        }
        return out;
    };
    std::cout << "{\n";
    std::cout << "  \"verdict\": \"" << verdict_to_string(jr.overall_verdict) << "\",\n";
    std::cout << "  \"runtime_ms\": " << jr.max_runtime_ms << ",\n";
    std::cout << "  \"memory_kb\": " << jr.max_memory_kb << ",\n";
    std::cout << "  \"compile_error\": \"" << esc(jr.compile_error) << "\",\n";
    std::cout << "  \"test_results\": [\n";
    for (size_t i = 0; i < jr.test_results.size(); i++) {
        const auto& tc = jr.test_results[i];
        std::cout << "    {\"id\": " << tc.test_id
                  << ", \"verdict\": \"" << verdict_to_string(tc.verdict)
                  << "\", \"runtime_ms\": " << tc.runtime_ms
                  << ", \"memory_kb\": " << tc.memory_kb << "}";
        if (i + 1 < jr.test_results.size()) std::cout << ",";
        std::cout << "\n";
    }
    std::cout << "  ]\n}\n";
}

int main(int argc, char* argv[]) {
    if (argc < 5) {
        std::cerr << "Usage: " << argv[0]
                  << " <source> <test_dir> <time_ms> <mem_kb> [lang]\n";
        return 1;
    }
    std::string src = argv[1], tdir = argv[2];
    int tms = std::atoi(argv[3]), mkb = std::atoi(argv[4]);
    std::string lang = (argc >= 6) ? argv[5] : "cpp";
    Judge judge;
    JudgeResult r = judge.evaluate(src, tdir, tms, mkb, lang);
    print_json(r);
    return 0;
}
