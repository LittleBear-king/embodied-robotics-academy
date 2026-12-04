#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef OWNED_BASE
#error build with a newly created private absolute staging directory
#endif
#define PROGRAM OWNED_BASE "/receipt"
#define WORK OWNED_BASE "/work"
#define MISSING OWNED_BASE "/missing-receipt"
#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)
#define CHILD(x) do { if (!(x)) _exit(125); } while (0)

enum target { ABS, BARE, ABSENT };
struct report { char text[192]; int status; };

static void failure(const char *step, int e) {
    char b[96]; int n = snprintf(b, sizeof b, "FAILURE stage=%s errno=%d\n", step, e);
    CHILD(n > 0 && (size_t)n < sizeof b);
    size_t i = 0;
    while (i < (size_t)n) {
        ssize_t z = write(STDOUT_FILENO, b + i, (size_t)n - i);
        if (z == -1 && errno == EINTR) continue;
        CHILD(z > 0 && (size_t)z <= (size_t)n - i);
        i += (size_t)z;
    }
    _exit(127);
}

static struct report run(enum target which, const char *label, const char *mode,
                         int purple, int own_path) {
    int p[2]; CHECK(pipe(p) == 0 && p[0] > STDERR_FILENO && p[1] > STDERR_FILENO);
    static char path_for_own[] = "PATH=" OWNED_BASE;
    static char empty_path[] = "PATH=";
    static char a[] = "LA024_CHILD_MARK=teal", b[] = "LA024_CHILD_MARK=purple";
    static char lang[] = "LC_ALL=C";
    char *env[] = {purple ? b : a, own_path ? path_for_own : empty_path, lang, NULL};
    char *args[] = {(char *)label, (char *)mode, NULL};
    const char *file = which == ABS ? PROGRAM : (which == BARE ? "receipt" : MISSING);

    pid_t child = fork(); CHECK(child >= 0);
    if (child == 0) {
        CHILD(close(p[0]) == 0 && dup2(p[1], STDOUT_FILENO) == STDOUT_FILENO &&
              close(p[1]) == 0);
        if (chdir(WORK) == -1) { int e = errno; failure("cwd", e); }
        execve(file, args, env);
        int e = errno;
        failure("exec", e);
    }
    CHECK(close(p[1]) == 0);
    struct report r = {{0}, -1};
    size_t used = 0;
    for (;;) {
        CHECK(used < sizeof r.text - 1);
        ssize_t n = read(p[0], r.text + used, sizeof r.text - 1 - used);
        if (n == -1 && errno == EINTR) continue;
        CHECK(n >= 0);
        if (n == 0) break;
        used += (size_t)n;
    }
    CHECK(close(p[0]) == 0);
    r.text[used] = '\0';
    pid_t got; int raw;
    do { got = waitpid(child, &raw, 0); } while (got == -1 && errno == EINTR);
    CHECK(got == child && WIFEXITED(raw));
    r.status = WEXITSTATUS(raw);
    return r;
}

static void expect_ok(struct report r, const char *mode, const char *mark,
                      const char *label, int code) {
    char b[192];
    int n=snprintf(b,sizeof b,"RECEIPT mode=%s mark=%s label=%s isolated=1 cwd=own\n",mode,mark,label);
    CHECK(n > 0 && (size_t)n < sizeof b && r.status == code && !strcmp(r.text,b));
}
static void expect_missing(struct report r) {
    char b[96];
    int n=snprintf(b,sizeof b,"FAILURE stage=exec errno=%d\n",ENOENT);
    CHECK(n > 0 && (size_t)n < sizeof b && r.status == 127 && !strcmp(r.text,b));
}
static void absolute(void) {
    struct report r=run(ABS,"receipt","normal",0,0);
    expect_ok(r,"normal","teal","receipt",0);
    puts("PASS absolute: owned program executed with empty PATH from a separate owned cwd");
}
static void env(int bad) {
    char before[1024], after[1024];
    CHECK(getcwd(before,sizeof before) && getenv("LA024_PARENT_MARK") &&
          !strcmp(getenv("LA024_PARENT_MARK"),"parent-only"));
    struct report a=run(ABS,"receipt","normal",0,0);
    struct report b=run(ABS,"receipt","normal",1,0);
    expect_ok(a,"normal","teal","receipt",0); expect_ok(b,"normal","purple","receipt",0);
    CHECK(getcwd(after,sizeof after) && !strcmp(before,after));
    CHECK(getenv("LA024_PARENT_MARK") && !strcmp(getenv("LA024_PARENT_MARK"),"parent-only"));
    if (bad) {
        fputs("EXPECTED_BAD 212: supplied environment chose values without inheriting the parent marker\n",stderr);
        exit(212);
    }
    puts("PASS environment: two child selections stayed independent; parent marker and cwd unchanged");
}
static void errors(int bad) {
    struct report x=run(ABSENT,"receipt","normal",0,0);
    struct report y=run(ABS,"receipt","returns127",0,0);
    expect_missing(x); expect_ok(y,"returns127","teal","receipt",127);
    CHECK(x.status == y.status && strcmp(x.text,y.text));
    if (bad) {
        fputs("EXPECTED_BAD 214: the same exit status could not identify whether exec failed\n",stderr);
        exit(214);
    }
    printf("PASS failure: owned absent program returned an explicit stage and errno=%d; trusted program can also exit 127\n", ENOENT);
}
static void basename(void) {
    struct report a=run(ABS,"receipt","normal",0,1);
    struct report b=run(BARE,"receipt","normal",0,1);
    expect_ok(a,"normal","teal","receipt",0); expect_missing(b);
    fputs("EXPECTED_BAD 211: direct execve of a basename did not search the curated PATH\n",stderr);
    exit(211);
}
static void argument_zero(void) {
    struct report r=run(ABS,"not-a-program-path","normal",0,0);
    expect_ok(r,"normal","teal","not-a-program-path",0);
    fputs("EXPECTED_BAD 213: argv[0] label did not select the executable\n",stderr);
    exit(213);
}

int main(int argc, char **argv) {
    struct sigaction own = {0};
    own.sa_handler = SIG_DFL;
    CHECK(sigemptyset(&own.sa_mask) == 0 && sigaction(SIGCHLD, &own, NULL) == 0);
    CHECK(OWNED_BASE[0] == '/');
    if (argc == 1) { absolute(); env(0); errors(0); return 0; }
    if (argc == 2 && !strcmp(argv[1],"bad-basename")) basename();
    else if (argc == 2 && !strcmp(argv[1],"bad-env-inherits")) env(1);
    else if (argc == 2 && !strcmp(argv[1],"bad-argv0")) argument_zero();
    else if (argc == 2 && !strcmp(argv[1],"bad-status127")) errors(1);
    else {
        fputs("usage: launcher [bad-basename|bad-env-inherits|bad-argv0|bad-status127]\n",stderr);
        return 2;
    }
    return 0;
}
