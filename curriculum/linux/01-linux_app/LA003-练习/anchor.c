#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
static void put(int d,const char *p,char value) {
    int fd=openat(d,p,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    assert(fd>=0);
    assert(write(fd,&value,1)==1);
    assert(close(fd)==0);
}
static char get(int d,const char *p,int flags) {
    int fd=openat(d,p,O_RDONLY|O_CLOEXEC|flags);
    assert(fd>=0);
    char c;
    assert(read(fd,&c,1)==1);
    assert(close(fd)==0);
    return c;
}
static void fail(int d,const char *p,int flags,int want) {
    int fd=openat(d,p,O_RDONLY|O_CLOEXEC|flags);
    int e=errno;
    assert(fd==-1 && e==want);
}
int main(void) {
    char base[]="/tmp/la003.XXXXXX";
    assert(mkdtemp(base)!=NULL);
    int root=open(base,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    int saved=open(".",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(root>=0 && saved>=0);
    assert(mkdirat(root,"old",0700)==0 && mkdirat(root,"elsewhere",0700)==0);
    int old=openat(root,"old",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    int other=openat(root,"elsewhere",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(old>=0 && other>=0);
    put(old,"input",'A');put(other,"input",'B');
    assert(fchdir(other)==0);
    assert(get(old,"input",0)=='A');
    assert(get(AT_FDCWD,"input",0)=='B');
    assert(renameat(root,"old",root,"moved")==0);
    assert(mkdirat(root,"old",0700)==0);
    int replacement=openat(root,"old",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(replacement>=0);
    put(replacement,"input",'C');
    assert(get(old,"input",0)=='A');
    assert(get(root,"old/input",0)=='C');
    char absolute[256];
    int n=snprintf(absolute,sizeof absolute,"%s/elsewhere/input",base);
    assert(n>0 && (size_t)n<sizeof absolute);
    assert(get(-1,absolute,0)=='B');
    fail(-1,"input",0,EBADF);
    fail(old,"missing",0,ENOENT);
    fail(old,"input/",0,ENOTDIR);
    assert(symlinkat("input",old,"leaf")==0);
    assert(get(old,"leaf",0)=='A');
    fail(old,"leaf",O_NOFOLLOW,ELOOP);
    assert(symlinkat("../elsewhere",old,"bridge")==0);
    assert(get(old,"bridge/input",O_NOFOLLOW)=='B');
    assert(fchdir(saved)==0);
    assert(unlinkat(old,"bridge",0)==0 && unlinkat(old,"leaf",0)==0);
    assert(unlinkat(old,"input",0)==0 && unlinkat(other,"input",0)==0 &&
           unlinkat(replacement,"input",0)==0);
    assert(close(old)==0 && close(other)==0 && close(replacement)==0 && close(saved)==0);
    assert(unlinkat(root,"moved",AT_REMOVEDIR)==0 && unlinkat(root,"old",AT_REMOVEDIR)==0 &&
           unlinkat(root,"elsewhere",AT_REMOVEDIR)==0);
    assert(close(root)==0 && rmdir(base)==0);
    puts("PASS: relative cwd comparison, rename and replacement, absolute, negative paths and links");
}
