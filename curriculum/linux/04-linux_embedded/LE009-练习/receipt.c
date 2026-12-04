/* Standalone time experiment: no bus, device, clock read or runtime setup. */
#include <stdio.h>
#include "stamp.h"

int main(void)
{
    if (puts("joint-service 0.1.0" STAMP_SUFFIX) == EOF || fflush(stdout) == EOF)
        return 1;
    return 0;
}
