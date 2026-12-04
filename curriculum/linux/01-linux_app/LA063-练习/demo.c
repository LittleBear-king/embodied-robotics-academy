#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <unistd.h>

static void need(int ok, const char *where) {
    if (!ok) { fprintf(stderr,"FAIL %s\n",where); exit(1); }
}
static int sample(int ep, unsigned mask) {
    struct epoll_event ev;
    int n = epoll_wait(ep,&ev,1,0);
    need(n >= 0,"wait");
    if(n) need(ev.events == mask && ev.data.u64 == 1,"flags and token");
    return n;
}
static void drain(int fd, const char *want) {
    char c;
    for (size_t i=0; i<strlen(want); ++i)
        need(read(fd,&c,1)==1 && c==want[i],"byte in sequence");
    ssize_t n=read(fd,&c,1);
    need(n==-1 && errno==EAGAIN,"drain to would-block");
}
static void run(int et) {
    int p[2];
    char c;
    int ep=epoll_create1(EPOLL_CLOEXEC);
    need(ep>=0 && pipe2(p,O_NONBLOCK | O_CLOEXEC)==0,"owned resources");
    struct epoll_event ev={.events=EPOLLIN | (et ? EPOLLET : 0),.data.u64=1};
    need(epoll_ctl(ep,EPOLL_CTL_ADD,p[0],&ev)==0,"register");
    need(sample(ep,0)==0,"initial empty");
    need(write(p[1],"ABC",3)==3 && sample(ep,EPOLLIN)==1,"initial edge");
    need(read(p[0],&c,1)==1 && c=='A',"partial read");
    int partial=sample(ep,EPOLLIN);
    need(partial==!et,"LT v ET pending data");
    drain(p[0],"BC");
    need(sample(ep,0)==0,"after drain");
    need(write(p[1],"D",1)==1 && sample(ep,EPOLLIN)==1,"refill");
    drain(p[0],"D");
    need(close(p[1])==0 && sample(ep,EPOLLHUP)==1,"end readiness");
    need(read(p[0],&c,1)==0,"EOF not EAGAIN");
    need(close(p[0])==0 && close(ep)==0,"close own resources");
    printf("%s first=1 after-A=%d residual=BC drained=EAGAIN refill=D close=EOF\n",
           et ? "ET" : "LT",partial);
}

int main(void) {
    run(0);
    run(1);
    return 0;
}
