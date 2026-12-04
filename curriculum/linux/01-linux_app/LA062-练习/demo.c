#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/epoll.h>
#include <unistd.h>

static void need(int ok, const char *stage) {
    if (!ok) { fprintf(stderr, "FAIL %s\n", stage); exit(1); }
}
static void ctl(int ep, int action, int fd, uint64_t t, int err) {
    struct epoll_event ev = {.events=EPOLLIN, .data.u64=t};
    int rc=epoll_ctl(ep,action,fd,action==EPOLL_CTL_DEL ? NULL : &ev);
    need(err ? (rc==-1 && errno==err) : rc==0, "control result");
}
static unsigned collect(int ep) {
    struct epoll_event ev[4];
    int n=epoll_wait(ep,ev,4,0);
    need(n>=0, "wait result");
    unsigned mask=0;
    for(int i=0;i<n;i++){
        uint64_t t=ev[i].data.u64;
        need(t>0 && t<4 && ev[i].events==EPOLLIN, "event shape");
        unsigned bit=1u << t;
        need(!(mask & bit),"unique token");
        mask|=bit;
    }
    return mask;
}

int main(void) {
    int ep=epoll_create1(EPOLL_CLOEXEC);
    int p[2], q[2];
    char c;
    need(ep>=0 && pipe(p)==0 && pipe(q)==0,"private resources");
    int alias=dup(p[0]);
    need(alias>=0 && alias!=p[0],"alias");
    ctl(ep,EPOLL_CTL_ADD,p[0],1,0);
    ctl(ep,EPOLL_CTL_ADD,p[0],1,EEXIST);
    ctl(ep,EPOLL_CTL_ADD,alias,2,0);
    ctl(ep,EPOLL_CTL_MOD,alias,3,0);
    ctl(ep,EPOLL_CTL_MOD,q[0],3,ENOENT);
    ctl(ep,EPOLL_CTL_DEL,q[0],0,ENOENT);
    puts("duplicate-add=EEXIST unregistered-mod-del=ENOENT");
    need(collect(ep)==0,"empty pipes");
    puts("empty=0");
    need(write(p[1],"A",1)==1,"private write A");
    need(collect(ep)==((1u<<1)|(1u<<3)),"two distinct registrations");
    puts("ready=1,3");
    need(read(alias,&c,1)==1 && c=='A' && collect(ep)==0,"shared buffer");
    puts("drained-through-alias=0");
    ctl(ep,EPOLL_CTL_DEL,alias,0,0);
    need(close(p[0])==0,"close original; alias still owns same description");
    need(write(p[1],"B",1)==1 && collect(ep)==(1u<<1),"registration outlives number");
    puts("after-original-close=1");
    need(read(alias,&c,1)==1 && c=='B',"read through live alias");
    need(write(p[1],"C",1)==1 && collect(ep)==(1u<<1),"ready before final close");
    need(close(alias)==0 && collect(ep)==0,"last reader drops registration");
    puts("after-last-alias-close=0");
    need(close(p[1])==0 && close(q[0])==0 && close(q[1])==0 && close(ep)==0,"close owned resources");
    return 0;
}
