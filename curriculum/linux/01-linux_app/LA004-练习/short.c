#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum state { COMPLETE, EOF_BEFORE_FULL, STOPPED, NO_PROGRESS };
struct result { enum state state; size_t done; int error; };
typedef ssize_t (*step)(void *,char *,size_t);
static struct result all(step call, void *ctx, char *p,size_t n,int reading) {
    size_t i=0;
    while(i<n) {
        /* Bounds each single request independently of size_t width. */
        size_t k=n-i < 8192 ? n-i : 8192;
        ssize_t r=call(ctx,p+i,k);
        int e=errno;
        if(r>0) i+=(size_t)r;
        else if(r==0) return (struct result){reading? EOF_BEFORE_FULL:NO_PROGRESS,i,0};
        else if(e!=EINTR) return (struct result){STOPPED,i,e};
    }
    return (struct result){COMPLETE,i,0};
}
struct sink { int fd; unsigned calls; size_t limit; int fault; };
static ssize_t capped_write(void *opaque,char *p,size_t n) {
    struct sink *s=opaque;
    unsigned k=++s->calls;
    if(k==2 && s->fault) {
        if(s->fault==1) { errno=EINTR; return -1; }
        if(s->fault==2) { errno=ENOSPC; return -1; }
        return 0;
    }
    return write(s->fd,p,n<s->limit?n:s->limit);
}
static ssize_t actual_read(void *opaque,char *p,size_t n) {
    return read(*(int *)opaque,p,n);
}
int main(void) {
    FILE *f=tmpfile(); assert(f);
    /* No buffered stdio data operation is interleaved with descriptor calls. */
    int fd=fileno(f); assert(fd>=0);
    char inp[]="abcde", dst[8];
    struct sink s={fd,0,2,1};
    struct result r=all(capped_write,&s,inp,5,0);
    assert(r.state==COMPLETE && r.done==5 && s.calls==4);
    assert(lseek(fd,0,SEEK_SET)==0);
    memset(dst,'?',sizeof dst);
    r=all(actual_read,&fd,dst,sizeof dst,1);
    assert(r.state==EOF_BEFORE_FULL && r.done==5 && !memcmp(inp,dst,5)
           && dst[5]=='?');
    assert(ftruncate(fd,0)==0 && lseek(fd,0,SEEK_SET)==0);
    s=(struct sink){fd,0,2,2};
    r=all(capped_write,&s,inp,5,0);
    assert(r.state==STOPPED && r.done==2 && r.error==ENOSPC &&
           lseek(fd,0,SEEK_END)==2);
    assert(ftruncate(fd,0)==0 && lseek(fd,0,SEEK_SET)==0);
    s=(struct sink){fd,0,2,3};
    r=all(capped_write,&s,inp,5,0);
    assert(r.state==NO_PROGRESS && r.done==2);
    r=all(capped_write,&s,inp,0,0);
    assert(r.state==COMPLETE && r.done==0 && s.calls==2);
    assert(fclose(f)==0);
    puts("PASS: real short EOF; capped writes; injected EINTR / ENOSPC / zero; zero-length request");
}
