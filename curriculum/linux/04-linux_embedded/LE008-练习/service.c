/* Classroom command only: no daemon, I/O device or application setup. */
#include <stdio.h>
#include <string.h>

static const char usage[] = "usage: joint-service --version | --help\n";
static const char version[] = "joint-service 0.1.0\n";

static int report(const char *text)
{
    if (fputs(text, stdout) == EOF || fflush(stdout) == EOF) {
        fputs("joint-service: output failed\n", stderr);
        return 1;
    }
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--version") == 0)
        return report(version);
    if (argc == 2 && strcmp(argv[1], "--help") == 0)
        return report(usage);
    fputs(usage, stderr);
    return 2;
}
