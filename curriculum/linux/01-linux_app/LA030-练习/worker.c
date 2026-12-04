#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdbool.h>
#include <string.h>
#include <unistd.h>

static bool write_all(const char *src, size_t size)
{
    size_t done = 0;
    while (done < size) {
        ssize_t n = write(STDOUT_FILENO, src + done, size - done);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return false;
        done += (size_t)n;
    }
    return true;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 90;
    bool short_output = strcmp(argv[1], "short") == 0;
    bool nonzero = strcmp(argv[1], "nonzero") == 0;
    if (!short_output && !nonzero && strcmp(argv[1], "good") != 0)
        return 91;
    char byte = 0;
    ssize_t n;
    do {
        n = read(STDIN_FILENO, &byte, 1);
    } while (n < 0 && errno == EINTR);
    if (n != 0)
        return 92;
    if (!write_all("CAL=7\n", short_output ? 5U : 6U))
        return 93;
    return nonzero ? 19 : 0;
}
