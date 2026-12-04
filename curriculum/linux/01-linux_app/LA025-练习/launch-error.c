#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef OWNED_BASE
#error build in a newly created private absolute staging directory
#endif
#define TARGET OWNED_BASE "/receipt"
#define MISS_PROGRAM OWNED_BASE "/no-program"
#define WORK OWNED_BASE "/work"
#define MISS_WORK OWNED_BASE "/no-work"

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr,"FAIL line %d: %s (errno at check=%d)\n",__LINE__,#x,errno); exit(1); \
} } while (0)
#define CHILD(x) do { if (!(x)) _exit(125); } while (0)

enum { WIRE = 8, SETUP = 1, REPLACE = 2 };
enum case_type { GOOD, SAME_CODE, NO_PROGRAM, NO_DIRECTORY, TRUNCATED, CORRUPT, EXTRA, SILENT };
enum class { NO_REPORT, VALID_ERROR, SHORT_FRAME, BAD_FRAME, EXTRA_FRAME, READ_FAILURE };
struct event { enum class kind; unsigned stage, parts; size_t bytes; int error; };
struct observation { struct event startup; char data[96]; int status; };

static void pack(unsigned char p[WIRE], unsigned stage, unsigned error) {
    uint32_t e = error;
    p[0]=0x4c; p[1]=0x32; p[2]=1; p[3]=(unsigned char)stage;
    for (unsigned i=0; i<4; ++i) p[4+i]=(unsigned char)(e >> (24-8*i));
}

static void transfer(int fd, const unsigned char *p, size_t n) {
    size_t i=0;
    while (i<n) {
        ssize_t w=write(fd,p+i,n-i);
        if (w == -1 && errno == EINTR) continue;
        CHILD(w > 0 && (size_t)w <= n-i);
        i+=(size_t)w;
    }
}

static void report_and_exit(int fd, unsigned stage, int error) {
    unsigned char b[WIRE]; CHILD(error > 0);
    pack(b,stage,(unsigned)error); transfer(fd,b,sizeof b);
    _exit(127);
}

static struct event read_error(int fd) {
    struct event r={0}; unsigned char b[WIRE];
    while (r.bytes < WIRE) {
        size_t amount = WIRE-r.bytes < 2 ? WIRE-r.bytes : 2;
        ssize_t n=read(fd,b+r.bytes,amount); int e=errno;
        if (n == -1 && e == EINTR) continue;
        if (n == -1) { r.kind=READ_FAILURE; r.error=e; return r; }
        if (n == 0) { r.kind=r.bytes ? SHORT_FRAME : NO_REPORT; return r; }
        ++r.parts; r.bytes+=(size_t)n;
    }
    unsigned char extra; ssize_t z;
    do { z=read(fd,&extra,1); } while (z == -1 && errno == EINTR);
    if (z == -1) { r.kind=READ_FAILURE; r.error=errno; return r; }
    if (z > 0) { r.kind=EXTRA_FRAME; return r; }
    uint32_t e=0;
    for (unsigned i=0; i<4; ++i) e=(e<<8) | b[4+i];
    if (b[0]!=0x4c || b[1]!=0x32 || b[2]!=1 ||
        (b[3]!=SETUP && b[3]!=REPLACE) || !e || e > INT_MAX) {
        r.kind=BAD_FRAME; return r;
    }
    r.kind=VALID_ERROR; r.stage=b[3]; r.error=(int)e; return r;
}

static void read_data(int fd, char *p, size_t cap) {
    size_t i=0;
    for (;;) {
        CHECK(i < cap-1);
        ssize_t n=read(fd,p+i,cap-1-i);
        if (n == -1 && errno == EINTR) continue;
        CHECK(n >= 0);
        if (n == 0) break;
        i+=(size_t)n;
    }
    p[i]='\0';
}

static struct observation run(enum case_type which) {
    int err[2],out[2];
    CHECK(pipe2(err,O_CLOEXEC)==0 && pipe2(out,O_CLOEXEC)==0);
    CHECK(err[0]>STDERR_FILENO && err[1]>STDERR_FILENO &&
          out[0]>STDERR_FILENO && out[1]>STDERR_FILENO);
    int f=fcntl(err[1],F_GETFD); CHECK(f>=0 && (f & FD_CLOEXEC));
    char name[]="receipt", plain[]="ok", same[]="same";
    char *av[]={name, which == SAME_CODE ? same : plain, NULL};
    char lang[]="LC_ALL=C"; char *ev[]={lang,NULL};
    pid_t p=fork(); CHECK(p>=0);
    if (p==0) {
        CHILD(close(err[0])==0 && close(out[0])==0 &&
              dup2(out[1],STDOUT_FILENO)==STDOUT_FILENO && close(out[1])==0);
        if (which == SILENT) _exit(126);
        if (which == TRUNCATED || which == CORRUPT || which == EXTRA) {
            unsigned char b[WIRE+1]; pack(b,REPLACE,ENOENT);
            if (which == CORRUPT) b[2]=9;
            b[WIRE]=0x55;
            transfer(err[1],b,which == TRUNCATED ? 3u : (which == EXTRA ? WIRE+1u : WIRE));
            _exit(127);
        }
        if (chdir(which == NO_DIRECTORY ? MISS_WORK : WORK)==-1) {
            int e=errno; report_and_exit(err[1],SETUP,e);
        }
        execve(which == NO_PROGRAM ? MISS_PROGRAM : TARGET,av,ev);
        int e=errno; report_and_exit(err[1],REPLACE,e);
    }
    CHECK(close(err[1])==0 && close(out[1])==0);
    struct observation o={.startup=read_error(err[0])};
    CHECK(close(err[0])==0);
    read_data(out[0],o.data,sizeof o.data);
    CHECK(close(out[0])==0);
    pid_t collected; int raw;
    do { collected=waitpid(p,&raw,0); } while (collected==-1 && errno==EINTR);
    CHECK(collected==p && WIFEXITED(raw));
    o.status=WEXITSTATUS(raw);
    return o;
}

static void expect_failure(struct observation o, unsigned stage) {
    CHECK(o.startup.kind==VALID_ERROR && o.startup.stage==stage && o.startup.error==ENOENT &&
          o.startup.parts>=4 && o.startup.bytes==WIRE && !o.data[0] && o.status==127);
}
static void good(void) {
    struct observation o=run(GOOD);
    CHECK(o.startup.kind==NO_REPORT && o.startup.bytes==0 && o.status==0 &&
          !strcmp(o.data,"APP own receipt\n"));
    puts("PASS success: error channel closed on exec; independent trusted business data received");
}
static void identical(int bad) {
    struct observation e=run(NO_PROGRAM), a=run(SAME_CODE);
    expect_failure(e,REPLACE);
    CHECK(a.startup.kind==NO_REPORT && a.status==e.status && a.status==127 &&
          !strcmp(a.data,"FAILURE stage=exec (this line is business data)\n"));
    if (bad) {
        fputs("EXPECTED_BAD 221: equal code 127 and error-looking data did not imply the same launch\n",stderr);
        exit(221);
    }
    puts("PASS equal codes: real exec error had its frame; already executed program returned 127");
}
static void setup(void) {
    expect_failure(run(NO_DIRECTORY),SETUP);
    puts("PASS setup error: independent frame reported the stage before exec; fragments reconstructed");
}
static void damaged(int n) {
    enum case_type t=n==222?TRUNCATED:(n==223?CORRUPT:(n==224?SILENT:EXTRA));
    struct observation o=run(t);
    CHECK(!o.data[0]);
    if (n==222) CHECK(o.startup.kind==SHORT_FRAME && o.startup.bytes==3 && o.startup.parts==2);
    if (n==223) CHECK(o.startup.kind==BAD_FRAME && o.startup.bytes==WIRE);
    if (n==224) CHECK(o.startup.kind==NO_REPORT && o.startup.bytes==0 && o.status==126);
    if (n==225) CHECK(o.startup.kind==EXTRA_FRAME && o.startup.bytes==WIRE);
    if (n!=224) CHECK(o.status==127);
    const char *why[]={"EOF cut off a partial control frame","wrong version was not a valid control frame",
                       "empty control pipe did not certify successful exec","one extra byte invalidated a full control frame"};
    fprintf(stderr,"EXPECTED_BAD %d: %s\n",n,why[n-222]);
    exit(n);
}

int main(int argc,char **argv) {
    struct sigaction own={0};
    own.sa_handler=SIG_DFL;
    CHECK(sigemptyset(&own.sa_mask)==0 && sigaction(SIGCHLD,&own,NULL)==0 && OWNED_BASE[0]=='/');
    if (argc==1) { good(); identical(0); setup(); return 0; }
    if (argc==2 && !strcmp(argv[1],"bad-same-code")) identical(1);
    else if (argc==2 && !strcmp(argv[1],"bad-truncated")) damaged(222);
    else if (argc==2 && !strcmp(argv[1],"bad-version")) damaged(223);
    else if (argc==2 && !strcmp(argv[1],"bad-empty")) damaged(224);
    else if (argc==2 && !strcmp(argv[1],"bad-extra")) damaged(225);
    else {
        fputs("usage: launch-error [bad-same-code|bad-truncated|bad-version|bad-empty|bad-extra]\n",stderr);
        return 2;
    }
    return 0;
}
