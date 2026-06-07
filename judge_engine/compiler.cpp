#include "compiler.hpp"
#include <unistd.h>
#include <sys/wait.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <signal.h>
#include <cstring>
#include <fstream>
#include <sstream>

CompileResult Compiler::compile(const std::string& source_file,
                                const std::string& output_binary,
                                const std::string& language,
                                int timeout_sec) {
    CompileResult result;
    result.output_binary = output_binary;

    std::string error_file = output_binary + "_ce.txt";

    pid_t pid = fork();
    if (pid < 0) {
        result.success = false;
        result.error_message = "Fork failed during compilation";
        return result;
    }

    if (pid == 0) {
        FILE* ef = fopen(error_file.c_str(), "w");
        if (ef) { dup2(fileno(ef), STDERR_FILENO); fclose(ef); }
        int devnull = open("/dev/null", O_WRONLY);
        if (devnull >= 0) { dup2(devnull, STDOUT_FILENO); close(devnull); }

        if (language == "cpp") {
            execlp("g++", "g++", "-std=c++17", "-O2", "-o",
                   output_binary.c_str(), source_file.c_str(), "-lm", nullptr);
        } else if (language == "java") {
            execlp("javac", "javac", source_file.c_str(), nullptr);
        }
        _exit(127);
    }

    int status;
    int elapsed = 0;
    while (elapsed < timeout_sec) {
        pid_t w = waitpid(pid, &status, WNOHANG);
        if (w != 0) break;
        sleep(1);
        elapsed++;
    }
    if (elapsed >= timeout_sec) {
        kill(pid, SIGKILL);
        waitpid(pid, &status, 0);
        result.success = false;
        result.error_message = "Compilation timed out";
        return result;
    }

    if (WIFEXITED(status) && WEXITSTATUS(status) == 0) {
        result.success = true;
        result.error_message = "";
    } else {
        result.success = false;
        std::ifstream efs(error_file);
        if (efs.is_open()) {
            std::ostringstream oss;
            oss << efs.rdbuf();
            result.error_message = oss.str();
        } else {
            result.error_message = "Compilation failed";
        }
    }
    unlink(error_file.c_str());
    return result;
}
