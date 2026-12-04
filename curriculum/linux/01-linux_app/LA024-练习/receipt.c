#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#ifndef OWNED_BASE
#error build with a newly created private absolute staging directory
#endif
#define WORK OWNED_BASE "/work"

int main(int argc, char **argv) {
    if (argc != 2 || (strcmp(argv[1],"normal") && strcmp(argv[1],"returns127"))) return 91;
    if (strcmp(argv[0],"receipt") && strcmp(argv[0],"not-a-program-path")) return 92;
    const char *m=getenv("LA024_CHILD_MARK");
    if (!m || (strcmp(m,"teal") && strcmp(m,"purple")) || getenv("LA024_PARENT_MARK")) return 93;
    const char *path=getenv("PATH"), *lc=getenv("LC_ALL");
    if (!path || (path[0] && strcmp(path,OWNED_BASE)) || !lc || strcmp(lc,"C")) return 94;
    char cwd[1024];
    if (!getcwd(cwd,sizeof cwd) || strcmp(cwd,WORK)) return 95;
    if (printf("RECEIPT mode=%s mark=%s label=%s isolated=1 cwd=own\n",argv[1],m,argv[0]) < 0 ||
        fflush(stdout) != 0) return 96;
    return !strcmp(argv[1],"returns127") ? 127 : 0;
}
