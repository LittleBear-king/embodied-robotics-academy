#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/epoll.h>
#include <unistd.h>

static void need(int ok,const char *at) {
    if (!ok) { fprintf(stderr,"FAIL %s\n",at); exit(1); }
}
static void ctl(int ep,int op,int fd,uint64_t id) {
    struct epoll_event ev={.events=EPOLLIN|EPOLLONESHOT,.data.u64=id};
    need(epoll_ctl(ep,op,fd,&ev)==0,"control");
}
static void sample(int ep,int wanted,uint64_t id) {
    struct epoll_event ev;
    int n=epoll_wait(ep,&ev,1,0);
    need(n==wanted,"wait count");
    if(n) need(ev.events==EPOLLIN && ev.data.u64==id,"event identity");
}
int main(void) {
    int p[2];
    int ep=epoll_create1(EPOLL_CLOEXEC);
    char c;
    need(ep>=0 && pipe(p)==0,"owned resources");
    ctl(ep,EPOLL_CTL_ADD,p[0],1);
    sample(ep,0,0);
    need(write(p[1],"AB",2)==2,"local write");
    sample(ep,1,1);
    sample(ep,0,0);
    need(read(p[0],&c,1)==1 && c=='A',"A still pending");
    puts("armed=1 delivered=1 disabled=0 retained=A");
    ctl(ep,EPOLL_CTL_MOD,p[0],2);
    sample(ep,1,2);
    need(read(p[0],&c,1)==1 && c=='B',"B still pending");
    puts("rearm-pending=2 byte=B");
    need(write(p[1],"C",1)==1,"write while muted");
    sample(ep,0,0);
    ctl(ep,EPOLL_CTL_MOD,p[0],3);
    sample(ep,1,3);
    need(read(p[0],&c,1)==1 && c=='C',"C");
    puts("new-byte-muted=0 rearm=3 byte=C");
    ctl(ep,EPOLL_CTL_MOD,p[0],4);
    sample(ep,0,0);
    need(write(p[1],"D",1)==1,"after rearm");
    sample(ep,1,4);
    need(read(p[0],&c,1)==1 && c=='D',"D");
    puts("empty-rearm=0 later-byte=4 byte=D");
    need(epoll_ctl(ep,EPOLL_CTL_DEL,p[0],NULL)==0,"remove");
    need(close(p[0])==0 && close(p[1])==0 && close(ep)==0,"close own resources");
    return 0;
}
