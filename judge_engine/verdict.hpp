#pragma once
#include <string>

enum class Verdict {
    AC, WA, TLE, MLE, RE, CE, IE
};

inline std::string verdict_to_string(Verdict v) {
    switch (v) {
        case Verdict::AC:  return "AC";
        case Verdict::WA:  return "WA";
        case Verdict::TLE: return "TLE";
        case Verdict::MLE: return "MLE";
        case Verdict::RE:  return "RE";
        case Verdict::CE:  return "CE";
        case Verdict::IE:  return "IE";
    }
    return "IE";
}
