#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

static void require(int ok, const char *why) {
    if (!ok) { fprintf(stderr, "%s\n", why); exit(1); }
}
static int get(int fd) {
    unsigned char c = 0;
    require(read(fd, &c, 1) == 1, "expected one byte");
    return c;
}
int main(int argc, char **argv) {
    if (argc == 3 && strcmp(argv[1], "--check-closed") == 0) {
        char *end = NULL;
        long fd = strtol(argv[2], &end, 10);
        if (!end || *end || fd < 3 || fd > 2147483647) return 3;
        errno = 0;
        return (fcntl((int)fd, F_GETFD) == -1 && errno == EBADF) ? 0 : 3;
    }
    require(argc == 1, "run without arguments");
    char path[] = "./fd-ledger.XXXXXX";
    int made = mkstemp(path);
    require(made >= 0, "mkstemp");
    require(write(made, "ABCDE", 5) == 5, "fixture write");
    require(close(made) == 0, "close fixture writer");
    int parent = open(path, O_RDONLY | O_CLOEXEC);
    int separate = open(path, O_RDONLY | O_CLOEXEC);
    require(parent >= 3 && separate >= 3, "fixture opens");
    require(unlink(path) == 0, "remove fixture name");
    struct stat a, b;
    require(fstat(parent, &a) == 0 && fstat(separate, &b) == 0, "fstat");
    require(a.st_dev == b.st_dev && a.st_ino == b.st_ino, "same fixture object");
    int alias = dup(parent);
    require(alias >= 3, "dup");
    require(get(parent) == 'A' && get(alias) == 'B' && get(separate) == 'A',
            "shared cursor and independent cursor differ");
    puts("PASS same inode, two open descriptions; dup shares cursor");
    char c;
    require(pread(parent, &c, 1, 4) == 1 && c == 'E' && get(alias) == 'C',
            "pread preservation");
    puts("PASS pread(4) returns E without consuming the cursor");
    int flags = fcntl(parent, F_GETFL);
    require(flags >= 0 && fcntl(alias, F_SETFL, flags | O_NONBLOCK) == 0, "status flag");
    int flag_parent = fcntl(parent, F_GETFL), flag_alias = fcntl(alias, F_GETFL);
    int flag_sep = fcntl(separate, F_GETFL), desc_parent = fcntl(parent, F_GETFD);
    int desc_alias = fcntl(alias, F_GETFD);
    require(flag_parent >= 0 && flag_alias >= 0 && flag_sep >= 0
         && (flag_parent & O_NONBLOCK) && (flag_alias & O_NONBLOCK) && !(flag_sep & O_NONBLOCK)
         && desc_parent >= 0 && (desc_parent & FD_CLOEXEC) && desc_alias == 0, "flag identity");
    puts("PASS duplicated descriptor shares status flags, not close-on-exec");
    int guarded = fcntl(parent, F_DUPFD_CLOEXEC, 100);
    require(guarded >= 100, "guarded duplicate");
    char text[24];
    require(snprintf(text, sizeof text, "%d", guarded) > 0, "descriptor string");
    pid_t child = fork();
    require(child >= 0, "fork");
    if (!child) {
        if (fcntl(guarded, F_GETFD) == -1) _exit(4);
        execl("/proc/self/exe", "fd_ledger", "--check-closed", text, (char*)NULL);
        _exit(5);
    }
    int status;
    require(waitpid(child, &status, 0) == child && WIFEXITED(status) &&
            WEXITSTATUS(status) == 0 && fcntl(guarded, F_GETFD) >= 0,
            "child must inherit before successful exec and close only there");
    puts("PASS same child fd exists before exec and is closed after exec");
    require(close(parent) == 0 && get(alias) == 'D', "alias survived close");
    require(close(alias) == 0 && close(guarded) == 0 && close(separate) == 0, "close aliases");
    puts("PASS closing one table entry does not close remaining aliases");
    return 0;
}
