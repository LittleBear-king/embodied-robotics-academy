#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr,"FAIL line %d: %s (errno at check=%d)\n",__LINE__,#x,errno); exit(1); \
} } while (0)
#define CHILD(x) do { if (!(x)) _exit(95); } while (0)

enum { KEEP = 80, READ_CHUNK = 257, MAX_CAPACITY = 131072, MAX_LAPS = 65536 };
enum lane { OUTPUT, ERRORS };
enum mode { REGULAR, PRESSURE, SPLIT_END };
struct pipes { int out[2], err[2]; size_t cap[2]; };
struct ledger {
    int fd;
    size_t limit, seen, kept, dropped, reads;
    uint64_t sum;
    unsigned char prefix[KEEP];
};

static unsigned char item(enum lane lane, size_t i) {
    return lane == OUTPUT ? (unsigned char)('a' + i % 23) :
                            (unsigned char)('A' + i % 19);
}
static uint64_t expected(enum lane lane,size_t n) {
    uint64_t s=0; for (size_t i=0;i<n;++i) s+=item(lane,i); return s;
}
static struct pipes prepare(void) {
    struct pipes p;
    CHECK(pipe2(p.out,O_CLOEXEC)==0 && pipe2(p.err,O_CLOEXEC)==0);
    CHECK(p.out[0]>STDERR_FILENO && p.out[1]>STDERR_FILENO &&
          p.err[0]>STDERR_FILENO && p.err[1]>STDERR_FILENO);
    int a=fcntl(p.out[0],F_GETPIPE_SZ), b=fcntl(p.err[0],F_GETPIPE_SZ);
    CHECK(a>0 && b>0 && a<=MAX_CAPACITY && b<=MAX_CAPACITY);
    p.cap[0]=(size_t)a; p.cap[1]=(size_t)b;
    return p;
}
static void child_output(int fd,enum lane lane,size_t count) {
    unsigned char data[311];
    size_t i=0;
    while (i<count) {
        size_t n=count-i<sizeof data?count-i:sizeof data;
        for (size_t j=0;j<n;++j) data[j]=item(lane,i+j);
        ssize_t w=write(fd,data,n); int e=errno;
        if (w==-1 && e==EINTR) continue;
        CHILD(w>0 && (size_t)w<=n);
        i+=(size_t)w;
    }
}
static void nonblock(int fd) {
    int f=fcntl(fd,F_GETFL); CHECK(f>=0 && fcntl(fd,F_SETFL,f|O_NONBLOCK)==0);
}
static pid_t spawn(const struct pipes *p,enum mode mode,size_t a,size_t b,const int gate[2]) {
    pid_t who=fork(); CHECK(who>=0);
    if (who != 0) return who;
    CHILD(close(p->out[0])==0 && close(p->err[0])==0);
    CHILD(dup2(p->out[1],STDOUT_FILENO)==STDOUT_FILENO &&
          dup2(p->err[1],STDERR_FILENO)==STDERR_FILENO);
    CHILD(close(p->out[1])==0 && close(p->err[1])==0);
    if (mode==PRESSURE) {
        int f=fcntl(STDERR_FILENO,F_GETFL);
        CHILD(f>=0 && fcntl(STDERR_FILENO,F_SETFL,f|O_NONBLOCK)==0);
        size_t i=0;
        while (i<b) {
            unsigned char value=item(ERRORS,i);
            ssize_t w=write(STDERR_FILENO,&value,1); int e=errno;
            if (w==-1 && e==EINTR) continue;
            if (w==-1 && (e==EAGAIN || e==EWOULDBLOCK)) _exit(37);
            CHILD(w==1); ++i;
        }
        /* Unexpected without a reader: stderr fully completed, so stdout can be written. */
        child_output(STDOUT_FILENO,OUTPUT,a);
        _exit(96);
    }
    if (mode==SPLIT_END) {
        CHILD(gate && close(gate[1])==0);
        child_output(STDOUT_FILENO,OUTPUT,a);
        CHILD(close(STDOUT_FILENO)==0);
        char x='?'; ssize_t n;
        do { n=read(gate[0],&x,1); } while (n==-1 && errno==EINTR);
        CHILD(n==1 && x=='G' && close(gate[0])==0);
        child_output(STDERR_FILENO,ERRORS,b);
        _exit(5);
    }
    /* Deliberate class ordering: complete stderr, then output stdout. */
    child_output(STDERR_FILENO,ERRORS,b);
    child_output(STDOUT_FILENO,OUTPUT,a);
    _exit(5);
}
static void parent_setup(const struct pipes *p,struct ledger a[2],size_t keep_out,size_t keep_err) {
    CHECK(close(p->out[1])==0 && close(p->err[1])==0);
    CHECK(keep_out<=KEEP && keep_err<=KEEP);
    a[0]=(struct ledger){.fd=p->out[0],.limit=keep_out};
    a[1]=(struct ledger){.fd=p->err[0],.limit=keep_err};
    nonblock(a[0].fd); nonblock(a[1].fd);
}
static void consume(struct ledger *a) {
    unsigned char b[READ_CHUNK];
    ssize_t n; int e;
    do { n=read(a->fd,b,sizeof b); e=errno; } while (n==-1 && e==EINTR);
    if (n==-1 && (e==EAGAIN || e==EWOULDBLOCK)) return;
    CHECK(n>=0);
    if (n==0) { CHECK(close(a->fd)==0); a->fd=-1; return; }
    size_t total=(size_t)n;
    size_t free_room=a->limit-a->kept, save=total<free_room?total:free_room;
    if (save) memcpy(a->prefix+a->kept,b,save);
    a->seen+=total; a->kept+=save; a->dropped+=total-save; ++a->reads;
    for (size_t i=0;i<total;++i) a->sum+=b[i];
    CHECK(a->seen == a->kept+a->dropped && a->kept<=a->limit);
}
static void finish(struct ledger *a,size_t k) {
    CHECK(k>=1 && k<=2);
    for (unsigned lap=0;lap<MAX_LAPS;++lap) {
        struct pollfd p[2]; size_t active=0;
        for (size_t i=0;i<k;++i) {
            p[i]=(struct pollfd){.fd=a[i].fd,.events=POLLIN};
            if (a[i].fd>=0) ++active;
        }
        if (!active) return;
        int r;
        do { r=poll(p,(nfds_t)k,5000); } while (r==-1 && errno==EINTR);
        CHECK(r>0);
        for (size_t i=0;i<k;++i) {
            CHECK(!(p[i].revents & POLLNVAL));
            if (p[i].revents & (POLLIN | POLLHUP | POLLERR)) consume(&a[i]);
        }
    }
    CHECK(0);
}
static void joined(pid_t p,int code) {
    pid_t n; int raw;
    do { n=waitpid(p,&raw,0); } while (n==-1 && errno==EINTR);
    CHECK(n==p && WIFEXITED(raw) && WEXITSTATUS(raw)==code);
}
static void verify(struct ledger a,enum lane lane,size_t want) {
    CHECK(a.fd==-1 && a.seen==want && a.sum==expected(lane,want));
    size_t save=want<a.limit?want:a.limit;
    CHECK(a.kept==save && a.dropped==want-save);
    for (size_t i=0;i<save;++i) CHECK(a.prefix[i]==item(lane,i));
}

static void small(void) {
    struct pipes p=prepare(); struct ledger a[2];
    pid_t c=spawn(&p,REGULAR,37,29,NULL);
    parent_setup(&p,a,KEEP,KEEP); finish(a,2); joined(c,5);
    verify(a[0],OUTPUT,37); verify(a[1],ERRORS,29);
    puts("PASS small: two independently tracked streams; no drop");
}
static void large(int bad) {
    struct pipes p=prepare(); struct ledger a[2];
    size_t x=p.cap[0]+173,y=p.cap[1]+241;
    pid_t c=spawn(&p,REGULAR,x,y,NULL);
    parent_setup(&p,a,bad?0:17,bad?0:23);
    finish(a,2); joined(c,5);
    verify(a[0],OUTPUT,x); verify(a[1],ERRORS,y);
    CHECK(a[0].dropped && a[1].dropped && a[0].reads>1 && a[1].reads>1);
    if (bad) {
        CHECK(!a[0].kept && !a[1].kept);
        fputs("EXPECTED_BAD 232: zero retained bytes did not mean stop reading or count zero drop\n",stderr);
        exit(232);
    }
    printf("PASS drain: stdout seen=%zu kept=%zu discarded=%zu; stderr seen=%zu kept=%zu discarded=%zu\n",
           a[0].seen,a[0].kept,a[0].dropped,a[1].seen,a[1].kept,a[1].dropped);
}
static void pressure(void) {
    struct pipes p=prepare(); struct ledger a[2];
    pid_t c=spawn(&p,PRESSURE,1,p.cap[1]+1,NULL);
    parent_setup(&p,a,KEEP,KEEP);
    /* This wait is safe only because this probe writes nonblocking and exits on EAGAIN. */
    joined(c,37);
    finish(a,2);
    verify(a[0],OUTPUT,0); verify(a[1],ERRORS,p.cap[1]);
    fputs("EXPECTED_BAD 231: without draining stderr, the nonblocking probe stalled there before stdout\n",stderr);
    exit(231);
}
static void queued(void) {
    struct pipes p=prepare(); struct ledger a[2];
    pid_t c=spawn(&p,REGULAR,2,3,NULL);
    parent_setup(&p,a,KEEP,KEEP); joined(c,5);
    struct pollfd q[2]={{.fd=a[0].fd,.events=POLLIN},{.fd=a[1].fd,.events=POLLIN}};
    CHECK(poll(q,2,0)==2 && (q[0].revents&POLLHUP) && (q[1].revents&POLLHUP));
    finish(a,2); verify(a[0],OUTPUT,2); verify(a[1],ERRORS,3);
    fputs("EXPECTED_BAD 233: hangup on both streams still left valid pending data\n",stderr);
    exit(233);
}
static void distinct_end(int bad) {
    struct pipes p=prepare(); struct ledger a[2];
    int g[2]; CHECK(pipe2(g,O_CLOEXEC)==0);
    pid_t c=spawn(&p,SPLIT_END,1,1,g);
    CHECK(close(g[0])==0);
    parent_setup(&p,a,KEEP,KEEP); finish(a,1); verify(a[0],OUTPUT,1);
    char x='?'; ssize_t n=read(a[1].fd,&x,1); int e=errno;
    CHECK(n==-1 && (e==EAGAIN||e==EWOULDBLOCK));
    CHECK(write(g[1],"G",1)==1 && close(g[1])==0);
    finish(a,2); joined(c,5); verify(a[1],ERRORS,1);
    if (bad) {
        fputs("EXPECTED_BAD 234: stdout EOF did not imply stderr was finished\n",stderr);
        exit(234);
    }
    puts("PASS separate completion: stderr produced data after stdout EOF");
}

int main(int argc,char **argv) {
    struct sigaction own={0}; own.sa_handler=SIG_DFL;
    CHECK(sigemptyset(&own.sa_mask)==0 && sigaction(SIGCHLD,&own,NULL)==0);
    if (argc==1) { small(); large(0); distinct_end(0); return 0; }
    if (argc==2 && !strcmp(argv[1],"bad-serial")) pressure();
    else if (argc==2 && !strcmp(argv[1],"bad-stop-when-full")) large(1);
    else if (argc==2 && !strcmp(argv[1],"bad-hangup")) queued();
    else if (argc==2 && !strcmp(argv[1],"bad-one-eof")) distinct_end(1);
    else {
        fputs("usage: capture [bad-serial|bad-stop-when-full|bad-hangup|bad-one-eof]\n",stderr);
        return 2;
    }
    return 0;
}
