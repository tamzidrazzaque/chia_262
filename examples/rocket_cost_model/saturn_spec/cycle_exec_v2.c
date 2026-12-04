/*
 * Version 2 process-cycle wrapper for an unchanged benchmark executable.
 *
 * The child samples immediately before execvp; the parent samples after
 * waitpid. The interval therefore includes process launch, the command,
 * kernel scheduling and exit/wait handling. It is not an instruction-only
 * measurement. Each CSR sample is bracketed with a full memory/I/O fence;
 * the compiler memory clobber prevents C memory operations from moving across
 * the sample. The accepted Rocket core is in-order, and waitpid returns only
 * after the child has exited. Target scaling and output-completion controls
 * are still required before interpreting these rows as workload speedups.
 */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static uint64_t read_cycle_ordered(void)
{
    uint64_t value;
    __asm__ volatile("fence iorw,iorw\n\t"
                     "rdcycle %0\n\t"
                     "fence iorw,iorw"
                     : "=r"(value) : : "memory");
    return value;
}

static int write_all(int fd, const void *buffer, size_t length)
{
    const char *cursor = buffer;
    while (length != 0) {
        ssize_t written = write(fd, cursor, length);
        if (written < 0 && errno == EINTR)
            continue;
        if (written <= 0)
            return -1;
        cursor += written;
        length -= (size_t)written;
    }
    return 0;
}

static int read_all(int fd, void *buffer, size_t length)
{
    char *cursor = buffer;
    while (length != 0) {
        ssize_t received = read(fd, cursor, length);
        if (received < 0 && errno == EINTR)
            continue;
        if (received <= 0)
            return -1;
        cursor += received;
        length -= (size_t)received;
    }
    return 0;
}

static int shell_status(int status)
{
    if (WIFEXITED(status))
        return WEXITSTATUS(status);
    if (WIFSIGNALED(status))
        return 128 + WTERMSIG(status);
    return 125;
}

int main(int argc, char **argv)
{
    if (argc < 4 || strcmp(argv[2], "--") != 0) {
        dprintf(STDERR_FILENO,
                "usage: cycle-exec-v2 RECORD -- COMMAND [ARG ...]\n");
        return 125;
    }

    int pipefd[2];
    if (pipe(pipefd) != 0) {
        perror("cycle-exec-v2: pipe");
        return 125;
    }

    pid_t child = fork();
    if (child < 0) {
        perror("cycle-exec-v2: fork");
        close(pipefd[0]);
        close(pipefd[1]);
        return 125;
    }

    if (child == 0) {
        close(pipefd[0]);
        uint64_t start = read_cycle_ordered();
        if (write_all(pipefd[1], &start, sizeof(start)) != 0)
            _exit(125);
        close(pipefd[1]);
        execvp(argv[3], &argv[3]);
        perror("cycle-exec-v2: execvp");
        _exit(127);
    }

    close(pipefd[1]);
    uint64_t start = 0;
    int start_ok = read_all(pipefd[0], &start, sizeof(start));
    close(pipefd[0]);

    int status;
    while (waitpid(child, &status, 0) < 0) {
        if (errno == EINTR)
            continue;
        perror("cycle-exec-v2: waitpid");
        return 125;
    }

    uint64_t end = read_cycle_ordered();
    int command_status = shell_status(status);
    int record = open(argv[1], O_WRONLY | O_CREAT | O_EXCL, 0600);
    if (record < 0) {
        perror("cycle-exec-v2: open record");
        return 125;
    }

    int record_status = dprintf(record,
        "schema=2\n"
        "counter=rdcycle\n"
        "ordering=fence-iorw-memory-clobber\n"
        "scope=single-hart elapsed cycles from ordered pre-exec to ordered post-waitpid\n"
        "start=%" PRIu64 "\n"
        "end=%" PRIu64 "\n"
        "delta=%" PRIu64 "\n"
        "command_status=%d\n",
        start, end, end - start, command_status);
    if (record_status < 0 || close(record) != 0) {
        perror("cycle-exec-v2: write record");
        return 125;
    }
    if (start_ok != 0) {
        dprintf(STDERR_FILENO, "cycle-exec-v2: failed to receive start counter\n");
        return 125;
    }
    return command_status;
}
