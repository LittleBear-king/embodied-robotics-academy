#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
enum parse_status { OK, NO_DIGITS, BAD_SUFFIX, OUT_OF_RANGE };
/* Decimal grammar: optional sign then ASCII digits, no spaces.
   On failure out is not modified. */
static enum parse_status parse_speed(const char *s, int *out) {
    const char *p=s;
    if (*p=='+' || *p=='-') ++p;
    if (*p<'0' || *p>'9') return NO_DIGITS;
    char *end;
    errno=0;
    long n=strtol(s,&end,10);
    int e=errno;
    if (*end!='\0') return BAD_SUFFIX;
    if (e==ERANGE || n < -500 || n > 500) return OUT_OF_RANGE;
    *out=(int)n;
    return OK;
}
static void expect(const char *s,enum parse_status expected,int value) {
    int out=999;
    enum parse_status actual=parse_speed(s,&out);
    assert(actual==expected);
    assert(out==(expected==OK ? value : 999));
}
int main(void) {
    expect("",NO_DIGITS,0); expect("+",NO_DIGITS,0); expect(" 1",NO_DIGITS,0);
    expect("500x",BAD_SUFFIX,0); expect("-501",OUT_OF_RANGE,0);
    expect("9999999999999999999999999999999",OUT_OF_RANGE,0);
    expect("-500",OK,-500); expect("+500",OK,500); expect("0",OK,0);
    int pipefd[2]; assert(pipe(pipefd)==0);
    int f=fcntl(pipefd[0],F_GETFL);
    assert(f!=-1 && fcntl(pipefd[0],F_SETFL,f | O_NONBLOCK)!=-1);
    char buf[16];
    ssize_t n=read(pipefd[0],buf,sizeof buf);
    int e=errno;
    assert(n==-1 && (e==EAGAIN || e==EWOULDBLOCK));
    assert(write(pipefd[1],"ab",2)==2);
    errno=EACCES; /* artificial residue: do not assert its value on success */
    n=read(pipefd[0],buf,sizeof buf);
    assert(n==2 && !memcmp(buf,"ab",2));
    assert(close(pipefd[1])==0);
    n=read(pipefd[0],buf,sizeof buf);
    assert(n==0);
    n=read(-1,buf,sizeof buf); e=errno;
    assert(n==-1 && e==EBADF);
    assert(close(pipefd[0])==0);
    puts("PASS: decimal grammar, boundaries, retained output, would-block, short positive read, EOF, invalid descriptor");
    return 0;
}
