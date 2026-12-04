#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

struct local { FILE *first, *second; int observer; };
enum receipt { CONFIRMED, ACK_UNKNOWN };

static struct local local(int two) {
    char name[] = "/tmp/la012-owned-XXXXXX";
    int seed = mkstemp(name); CHECK(seed >= 0);
    int a = open(name, O_WRONLY | O_APPEND | O_CLOEXEC);
    int b = two ? open(name, O_WRONLY | O_APPEND | O_CLOEXEC) : -1;
    int r = open(name, O_RDONLY | O_CLOEXEC);
    int removed = unlink(name);
    CHECK(removed == 0 && close(seed) == 0 && a >= 0 && (!two || b >= 0) && r >= 0);
    FILE *first = fdopen(a, "ab"); CHECK(first != NULL);
    FILE *second = two ? fdopen(b, "ab") : NULL;
    CHECK(!two || second != NULL);
    return (struct local){first, second, r};
}

static off_t length(int fd) {
    struct stat st; CHECK(fstat(fd, &st) == 0); return st.st_size;
}

static void read_exact(int fd, const char *expect) {
    char got[32]; size_t n = strlen(expect);
    CHECK(n < sizeof got && pread(fd, got, sizeof got, 0) == (ssize_t)n);
    CHECK(memcmp(got, expect, n) == 0);
}

static void file_end(struct local *l) {
    CHECK(fclose(l->first) == 0);
    l->first = NULL;
    if (l->second) { CHECK(fclose(l->second) == 0); l->second = NULL; }
}

static void twice(void) {
    struct local l = local(0); char buf[BUFSIZ];
    CHECK(setvbuf(l.first, buf, _IOFBF, sizeof buf) == 0);
    CHECK(fputc('A', l.first) == 'A' && fputc('\n', l.first) == '\n');
    off_t before = length(l.observer);
    CHECK(before >= 0 && before <= 2);
    printf("OBSERVE before first flush size=%" PRIdMAX " (libc observation)\n", (intmax_t)before);
    CHECK(fflush(l.first) == 0 && !ferror(l.first));
    read_exact(l.observer, "A\n");
    CHECK(fflush(l.first) == 0);
    read_exact(l.observer, "A\n");
    CHECK(fputs("B\n", l.first) >= 0);
    file_end(&l);
    read_exact(l.observer, "A\nB\n");
    CHECK(close(l.observer) == 0);
    puts("PASS flush-twice: no new staging, no duplicate; close handed off the next record");
}

static void scope(void) {
    struct local a = local(0), b = local(0);
    char ab[BUFSIZ], bb[BUFSIZ];
    CHECK(setvbuf(a.first, ab, _IOFBF, sizeof ab) == 0);
    CHECK(setvbuf(b.first, bb, _IOFBF, sizeof bb) == 0);
    CHECK(fputc('A', a.first) == 'A' && fputc('B', b.first) == 'B');
    CHECK(fflush(a.first) == 0);
    read_exact(a.observer, "A");
    off_t b_now = length(b.observer);
    CHECK(b_now >= 0 && b_now <= 1);
    printf("OBSERVE B size after only A explicitly flushed=%" PRIdMAX " (libc observation)\n",
           (intmax_t)b_now);
    CHECK(fflush(b.first) == 0);
    read_exact(b.observer, "B");
    file_end(&a); file_end(&b);
    read_exact(a.observer, "A"); read_exact(b.observer, "B");
    CHECK(close(a.observer) == 0 && close(b.observer) == 0);
    puts("PASS scope: each stream has a verified hand-off; no global flush required");
}

static enum receipt stage(FILE *f, int simulate_lost_application_receipt) {
    CHECK(fputs("id=7\n", f) >= 0);
    CHECK(fflush(f) == 0);
    return simulate_lost_application_receipt ? ACK_UNKNOWN : CONFIRMED;
}

static void recovery(int bad) {
    struct local l = local(0);
    CHECK(stage(l.first, 1) == ACK_UNKNOWN);
    read_exact(l.observer, "id=7\n");
    if (bad) {
        CHECK(stage(l.first, 0) == CONFIRMED);
        read_exact(l.observer, "id=7\nid=7\n");
        file_end(&l);
        read_exact(l.observer, "id=7\nid=7\n");
        CHECK(close(l.observer) == 0);
        fputs("EXPECTED_BAD retry: app repeated a record already visible after a successful flush\n", stderr);
        exit(91);
    }
    /* The single-owner toy can confirm the entire expected file by indexed identity. */
    read_exact(l.observer, "id=7\n");
    file_end(&l); read_exact(l.observer, "id=7\n");
    CHECK(close(l.observer) == 0);
    puts("PASS recovery: simulated unknown receipt reconciled without issuing record twice");
}

static void two_producers(void) {
    struct local l = local(1); char a[BUFSIZ], b[BUFSIZ];
    CHECK(setvbuf(l.first, a, _IOFBF, sizeof a) == 0);
    CHECK(setvbuf(l.second, b, _IOFBF, sizeof b) == 0);
    CHECK(fputs("same\n", l.first) >= 0 && fputs("same\n", l.second) >= 0);
    CHECK(fflush(l.first) == 0 && fflush(l.second) == 0);
    read_exact(l.observer, "same\nsame\n");
    file_end(&l); read_exact(l.observer, "same\nsame\n");
    CHECK(close(l.observer) == 0);
    fputs("EXPECTED_BAD two-producers: both legitimate streams submitted the same record\n", stderr);
    exit(92);
}

static void not_discard(void) {
    struct local l = local(0);
    CHECK(fputs("A\n", l.first) >= 0 && fflush(l.first) == 0);
    read_exact(l.observer, "A\n");
    CHECK(fseek(l.first, 0L, SEEK_SET) == 0 && fflush(l.first) == 0);
    read_exact(l.observer, "A\n");
    file_end(&l); read_exact(l.observer, "A\n");
    CHECK(close(l.observer) == 0);
    fputs("EXPECTED_BAD discard: flush and stream rewind did not erase delivered output\n", stderr);
    exit(93);
}

int main(int argc, char **argv) {
    if (argc == 1) { twice(); scope(); recovery(0); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-retry") == 0) recovery(1);
    else if (argc == 2 && strcmp(argv[1], "bad-two-producers") == 0) two_producers();
    else if (argc == 2 && strcmp(argv[1], "bad-discard") == 0) not_discard();
    else {
        fputs("usage: flush [bad-retry|bad-two-producers|bad-discard]\n", stderr);
        return 2;
    }
    return 0;
}
