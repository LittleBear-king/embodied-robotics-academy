#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s (errno at check=%d)\n", \
            __LINE__, #x, errno); exit(1); } } while (0)

struct pair { int stream_fd, observer; };

static struct pair fixture(const char *seed) {
    char name[] = "/tmp/la011-owned-XXXXXX";
    int raw = mkstemp(name); CHECK(raw >= 0);
    size_t n = strlen(seed);
    if (n) CHECK(write(raw, seed, n) == (ssize_t)n);
    int stream_fd = open(name, O_RDWR | O_CLOEXEC);
    int observer = open(name, O_RDONLY | O_CLOEXEC);
    int removed = unlink(name);
    CHECK(removed == 0 && close(raw) == 0 && stream_fd >= 0 && observer >= 0);
    return (struct pair){stream_fd, observer};
}

static void see(int fd, const char *s) {
    char data[16]; size_t n = strlen(s);
    CHECK(n < sizeof data && pread(fd, data, sizeof data, 0) == (ssize_t)n);
    CHECK(!memcmp(data, s, n));
}

static void visibility(void) {
    struct pair p = fixture("");
    FILE *f = fdopen(p.stream_fd, "wb"); CHECK(f != NULL);
    char back[BUFSIZ]; CHECK(setvbuf(f, back, _IOFBF, sizeof back) == 0);
    CHECK(fputc('A', f) == 'A' && fputc('B', f) == 'B');
    struct stat st; CHECK(fstat(p.observer, &st) == 0);
    CHECK(st.st_size >= 0 && st.st_size <= 2);
    printf("OBSERVE independent file size before fflush=%lld (libc observation)\n",
           (long long)st.st_size);
    CHECK(fflush(f) == 0 && !ferror(f));
    see(p.observer, "AB");
    CHECK(fputc('C', f) == 'C');
    CHECK(fclose(f) == 0);
    see(p.observer, "ABC");
    CHECK(close(p.observer) == 0);
    puts("PASS visibility: independent observer sees flushed and closed content");
}

static void ownership(int bad) {
    struct pair p = fixture("");
    int retained = dup(p.stream_fd); CHECK(retained >= 0);
    FILE *f = fdopen(p.stream_fd, "wb"); CHECK(f != NULL);
    int borrowed = fileno(f); CHECK(borrowed == p.stream_fd && borrowed != retained);
    CHECK(fputs("AB", f) >= 0 && fclose(f) == 0);
    CHECK(fcntl(borrowed, F_GETFD) == -1 && errno == EBADF);
    see(retained, "AB"); see(p.observer, "AB");
    CHECK(close(retained) == 0 && close(p.observer) == 0);
    if (bad) {
        fputs("EXPECTED_BAD fileno-owner: borrowed integer ceased to exist after fclose\n", stderr);
        exit(82);
    }
    puts("PASS ownership: fdopen consumed on fclose, fileno only borrowed, dup survives");
}

static void update(void) {
    FILE *f = tmpfile(); CHECK(f != NULL);
    CHECK(fputs("ABCDE", f) >= 0);
    CHECK(fseek(f, 1L, SEEK_SET) == 0);
    CHECK(fgetc(f) == 'B' && ftell(f) == 2L);
    CHECK(fseek(f, 2L, SEEK_SET) == 0);
    CHECK(fputc('X', f) == 'X' && fflush(f) == 0);
    CHECK(fseek(f, 0L, SEEK_SET) == 0);
    char data[5];
    CHECK(fread(data, 1, sizeof data, f) == sizeof data &&
          !memcmp(data, "ABXDE", sizeof data));
    CHECK(fgetc(f) == EOF && feof(f) && !ferror(f));
    CHECK(fclose(f) == 0);
    puts("PASS update: explicit C stream direction transitions and EOF indicators");
}

static void pushback(void) {
    struct pair p = fixture("ABC");
    FILE *f = fdopen(p.stream_fd, "rb"); CHECK(f != NULL);
    CHECK(fgetc(f) == 'A' && ungetc('X', f) == 'X');
    char x = '?';
    CHECK(pread(p.observer, &x, 1, 0) == 1 && x == 'A');
    CHECK(fgetc(f) == 'X' && fgetc(f) == 'B');
    see(p.observer, "ABC");
    CHECK(fclose(f) == 0 && close(p.observer) == 0);
    fputs("EXPECTED_BAD raw-view: pushed-back stream byte did not replace stored byte\n", stderr);
    exit(81);
}

static void objects(void) {
    struct pair p = fixture("ABC");
    FILE *f = fdopen(p.stream_fd, "rb"); CHECK(f != NULL);
    unsigned char v[2][2];
    CHECK(fread(v, 2, 2, f) == 1);
    CHECK(v[0][0] == 'A' && v[0][1] == 'B' && feof(f) && !ferror(f));
    /* No read from the partially filled second object. */
    see(p.observer, "ABC");
    CHECK(fclose(f) == 0 && close(p.observer) == 0);
    fputs("EXPECTED_BAD object-count: returned one complete two-byte object, not one byte\n", stderr);
    exit(83);
}

int main(int argc, char **argv) {
    if (argc == 1) { visibility(); ownership(0); update(); return 0; }
    if (argc == 2 && strcmp(argv[1], "bad-raw-view") == 0) pushback();
    else if (argc == 2 && strcmp(argv[1], "bad-fileno-owner") == 0) ownership(1);
    else if (argc == 2 && strcmp(argv[1], "bad-object-count") == 0) objects();
    else {
        fputs("usage: streams [bad-raw-view|bad-fileno-owner|bad-object-count]\n", stderr);
        return 2;
    }
    return 0;
}
