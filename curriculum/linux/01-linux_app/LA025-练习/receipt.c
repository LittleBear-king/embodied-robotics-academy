#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
    if (argc!=2) return 90;
    if (!strcmp(argv[1],"ok")) {
        if (fputs("APP own receipt\n",stdout)==EOF || fflush(stdout)!=0) return 91;
        return 0;
    }
    if (!strcmp(argv[1],"same")) {
        if (fputs("FAILURE stage=exec (this line is business data)\n",stdout)==EOF ||
            fflush(stdout)!=0) return 92;
        return 127;
    }
    return 93;
}
