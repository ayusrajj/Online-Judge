#include "executor.hpp"
#include <unistd.h>
#include <sys/wait.h>
#include <sys/time.h>
#include <sys/resource.h>
#include <signal.h>
#include <fcntl.h>
#include <cstring>
#include <chrono>
#include <fstream>
#include <sstream>

ExecutionResult Executor::execute(const std::string& binary_path,
                                  const std::string& input_file,
                                  const std::string& stdout_file,
                                  const std::string& stderr_file,
                                  int time_limit_ms,
                                  int memory_limit_kb) {
    ExecutionResult result;
    auto wall_start = std::chrono::steady_clock::now();

    pid_t pid = fork();
    if (pid < 0) {
        result.exit_code = -1;
        result.stderr_output = "fork() failed";
        return result;
    }

    if (pid == 0) {
        int in_fd = open(input_file.c_str(), O_RDONLY);
        if (in_fd >= 0) { dup2(in_fd, STDIN_FILENO); close(in_fd); }

        int out_fd = open(stdout_file.c_str(), O_WRONLY|O_CREAT|O_TRUNC, 0644);
        if (out_fd >= 0) { dup2(out_fd, STDOUT_FILENO); close(out_fd); }

        int err_fd = open(stderr_file.c_str(), O_WRONLY|O_CREAT|O_TRUNC, 0644);
        if (err_fd >= 0) { dup2(err_fd, STDERR_FILENO); close(err_fd); }

        struct rlimit rl;

        rl.rlim_cur = (time_limit_ms / 1000) + 1;
        rl.rlim_max = (time_limit_ms / 1000) + 2;
        setrlimit(RLIMIT_CPU, &rl);

        rl.rlim_cur = (rlim_t)memory_limit_kb * 1024;
        rl.rlim_max = (rlim_t)memory_limit_kb * 1024 + 16*1024*1024;
        setrlimit(RLIMIT_AS, &rl);

        rl.rlim_cur = 64*1024*1024;
        rl.rlim_max = 64*1024*1024;
        setrlimit(RLIMIT_STACK, &rl);

        rl.rlim_cur = 0; rl.rlim_max = 0;
        setrlimit(RLIMIT_CORE, &rl);

        rl.rlim_cur = 64*1024*1024; rl.rlim_max = 64*1024*1024;
        setrlimit(RLIMIT_FSIZE, &rl);

        rl.rlim_cur = 0; rl.rlim_max = 0;
        setrlimit(RLIMIT_NPROC, &rl);

        execl(binary_path.c_str(), binary_path.c_str(), nullptr);
        _exit(127);
    }

    int status = 0;
    int wall_limit_ms = time_limit_ms + 2000;

    while (true) {
        pid_t w = waitpid(pid, &status, WNOHANG);
        if (w != 0) break;
        auto now = std::chrono::steady_clock::now();
        long elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(now - wall_start).count();
        if (elapsed > wall_limit_ms) {
            kill(pid, SIGKILL);
            waitpid(pid, &status, 0);
            result.timed_out = true;
            break;
        }
        usleep(1000);
    }

    auto wall_end = std::chrono::steady_clock::now();
    result.runtime_ms = std::chrono::duration_cast<std::chrono::milliseconds>(wall_end - wall_start).count();

    struct rusage usage;
    getrusage(RUSAGE_CHILDREN, &usage);
    result.memory_kb = usage.ru_maxrss;

    if (WIFEXITED(status)) result.exit_code = WEXITSTATUS(status);
    if (WIFSIGNALED(status)) {
        result.signal_num = WTERMSIG(status);
        if (result.signal_num == SIGXCPU) result.timed_out = true;
    }

    auto read_file = [](const std::string& path) -> std::string {
        std::ifstream f(path);
        if (!f.is_open()) return "";
        std::ostringstream oss;
        oss << f.rdbuf();
        return oss.str();
    };

    result.stdout_output = read_file(stdout_file);
    result.stderr_output = read_file(stderr_file);
    return result;
}
