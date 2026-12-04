#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(CHAR_BIT == 8, "this fixture needs eight-bit octets");

#define CHECK(x) do { if (!(x)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); exit(1); } } while (0)

enum { HEADER = 6, TRAILER = 2, MAX_PAYLOAD = 64, MAX_FRAME = HEADER + MAX_PAYLOAD + TRAILER };
enum kind { DATA = 1, HEARTBEAT = 2 };
enum state { RECORD, END, CUT_HEADER, CUT_PAYLOAD, CUT_CHECK,
             BAD_HEADER, BAD_LENGTH, BAD_CRC, IO_ERROR };
struct record { unsigned kind, size; unsigned char body[MAX_PAYLOAD]; };
struct result { enum state state; size_t got, need; };
enum seen { ALL, AT_END, FAILED };
struct read_result { enum seen state; size_t amount; };

static uint16_t crc_update(uint16_t crc, const unsigned char *b, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        crc = (uint16_t)(crc ^ ((uint32_t)b[i] << 8));
        for (unsigned k = 0; k < 8; ++k) {
            uint32_t next = (uint32_t)crc << 1;
            if (crc & UINT16_C(0x8000)) next ^= UINT32_C(0x1021);
            crc = (uint16_t)next;
        }
    }
    return crc;
}

static uint16_t be16(const unsigned char *b) {
    return (uint16_t)(((uint32_t)b[0] << 8) | b[1]);
}
static void put16(unsigned char *b, uint16_t n) {
    b[0] = (unsigned char)(n >> 8); b[1] = (unsigned char)n;
}

static int valid_size(unsigned kind, size_t n) {
    if (n > MAX_PAYLOAD) return 0;
    return (kind == DATA && n >= 1) || (kind == HEARTBEAT && n == 0);
}

static size_t encode(unsigned char dst[MAX_FRAME], unsigned kind,
                     const unsigned char *body, size_t n) {
    CHECK(valid_size(kind, n));
    dst[0] = 0x4c; dst[1] = 0x51; dst[2] = 1; dst[3] = (unsigned char)kind;
    put16(dst + 4, (uint16_t)n);
    if (n) memcpy(dst + HEADER, body, n);
    uint16_t c = crc_update(UINT16_C(0xffff), dst, HEADER + n);
    put16(dst + HEADER + n, c);
    return HEADER + n + TRAILER;
}

static struct read_result pull(FILE *f, unsigned char *b, size_t n) {
    size_t i = 0;
    while (i < n) {
        size_t count = fread(b + i, 1, n - i, f);
        i += count;
        if (ferror(f)) return (struct read_result){FAILED, i};
        if (i == n) break;
        if (feof(f)) return (struct read_result){AT_END, i};
        if (count == 0) return (struct read_result){FAILED, i};
    }
    return (struct read_result){ALL, i};
}

static struct result parse(FILE *f, struct record *out) {
    unsigned char h[HEADER], trailer[TRAILER];
    struct read_result head = pull(f, h, sizeof h);
    if (head.state == FAILED) return (struct result){IO_ERROR, head.amount, HEADER};
    if (head.state == AT_END) {
        return (struct result){head.amount == 0 ? END : CUT_HEADER, head.amount, HEADER};
    }
    if (h[0] != 0x4c || h[1] != 0x51 || h[2] != 1 || (h[3] != DATA && h[3] != HEARTBEAT))
        return (struct result){BAD_HEADER, HEADER, HEADER};

    unsigned n = be16(h + 4);
    if (!valid_size(h[3], n)) return (struct result){BAD_LENGTH, HEADER, HEADER};

    size_t total = HEADER + (size_t)n + TRAILER;
    struct record staged = {.kind = h[3], .size = n};
    struct read_result body = pull(f, staged.body, n);
    if (body.state != ALL)
        return (struct result){body.state == FAILED ? IO_ERROR : CUT_PAYLOAD, HEADER + body.amount, total};
    struct read_result tail = pull(f, trailer, sizeof trailer);
    if (tail.state != ALL)
        return (struct result){tail.state == FAILED ? IO_ERROR : CUT_CHECK, HEADER + n + tail.amount, total};

    uint16_t crc = crc_update(UINT16_C(0xffff), h, sizeof h);
    crc = crc_update(crc, staged.body, n);
    if (crc != be16(trailer)) return (struct result){BAD_CRC, total, total};
    *out = staged;
    return (struct result){RECORD, total, total};
}

static FILE *fixture(const unsigned char *bytes, size_t n) {
    FILE *f = tmpfile(); CHECK(f != NULL);
    if (n) CHECK(fwrite(bytes, 1, n, f) == n);
    CHECK(fflush(f) == 0 && fseek(f, 0L, SEEK_SET) == 0);
    return f;
}

static void canonical(void) {
    const unsigned char v[] = {0x31,0x32,0x33,0x34,0x35,0x36,0x37,0x38,0x39};
    CHECK(crc_update(UINT16_C(0xffff), v, sizeof v) == UINT16_C(0x29b1));
    const unsigned char encoded[] = {0x4c,0x51,1,1,0,3,0x41,0x42,0x43,0x21,0x85};
    unsigned char b[MAX_FRAME];
    size_t n = encode(b, DATA, encoded + HEADER, 3);
    CHECK(n == sizeof encoded && memcmp(b, encoded, sizeof encoded) == 0);
    FILE *f = fixture(encoded, sizeof encoded); struct record r;
    struct result got = parse(f, &r);
    CHECK(got.state == RECORD && got.got == n && got.need == n);
    CHECK(r.kind == DATA && r.size == 3 && !memcmp(r.body, encoded + HEADER, 3));
    CHECK(fclose(f) == 0);
    puts("PASS canonical: independent CRC and fixed wire bytes");
}

static void sequence(void) {
    unsigned char b[2 * MAX_FRAME], data[] = {0, 0x7f, 0x0a, 0xff};
    size_t n = encode(b, DATA, data, sizeof data);
    n += encode(b + n, HEARTBEAT, NULL, 0);
    FILE *f = fixture(b, n); struct record r;
    CHECK(parse(f, &r).state == RECORD && r.kind == DATA &&
          r.size == sizeof data && !memcmp(r.body, data, sizeof data));
    struct result heart = parse(f, &r);
    CHECK(heart.state == RECORD && heart.got == HEADER + TRAILER &&
          r.kind == HEARTBEAT && r.size == 0);
    struct result end = parse(f, &r);
    CHECK(end.state == END && end.got == 0 && r.kind == HEARTBEAT);
    CHECK(fclose(f) == 0);
    puts("PASS sequence: binary DATA and complete empty HEARTBEAT before natural END");
}

static void boundary(void) {
    unsigned char b[MAX_FRAME], body[MAX_PAYLOAD];
    for (size_t i = 0; i < sizeof body; ++i) body[i] = (unsigned char)i;
    size_t n = encode(b, DATA, body, sizeof body);
    CHECK(n == MAX_FRAME && b[4] == 0 && b[5] == MAX_PAYLOAD);
    FILE *f = fixture(b, n); struct record r;
    CHECK(parse(f, &r).state == RECORD && r.size == MAX_PAYLOAD &&
          !memcmp(r.body, body, sizeof body));
    CHECK(parse(f, &r).state == END && fclose(f) == 0);
    puts("PASS boundary: inclusive payload limit and exact body recovery");
}

static void negative(int which) {
    const unsigned char data[] = {0x41,0x42,0x43};
    unsigned char b[MAX_FRAME];
    size_t n = encode(b, DATA, data, sizeof data);
    size_t given = n, goal = n, observed = n;
    enum state want = BAD_CRC; const char *why = "checksum mismatch after complete length";
    switch (which) {
    case 101:
        given = observed = HEADER - 1; goal = HEADER;
        want = CUT_HEADER; why = "end within header"; break;
    case 102:
        given = observed = HEADER + 2;
        want = CUT_PAYLOAD; why = "end within payload"; break;
    case 103:
        given = observed = n - 1;
        want = CUT_CHECK; why = "end within checksum"; break;
    case 104:
        put16(b + 4, MAX_PAYLOAD + 1); observed = goal = HEADER;
        want = BAD_LENGTH; why = "oversized length rejected before consuming payload"; break;
    case 105:
        b[HEADER] ^= 1; break;
    case 106:
        b[2] = 2; observed = goal = HEADER;
        want = BAD_HEADER; why = "unknown version rejected before payload"; break;
    case 107:
        put16(b + 4, 0); observed = goal = HEADER;
        want = BAD_LENGTH; why = "DATA with zero length is not an empty HEARTBEAT"; break;
    default: CHECK(0);
    }
    FILE *f = fixture(b, given);
    struct record out = {.kind = 9, .size = 31, .body = {0x55}};
    struct result r = parse(f, &out);
    CHECK(r.state == want && r.got == observed && r.need == goal);
    CHECK(out.kind == 9 && out.size == 31 && out.body[0] == 0x55);
    CHECK(ftell(f) == (long)observed && fclose(f) == 0);
    fprintf(stderr, "EXPECTED_BAD %d: %s; got=%zu need=%zu; no record published\n",
            which, why, observed, goal);
    exit(which);
}

int main(int argc, char **argv) {
    static const char *names[] = {"bad-header-cut","bad-payload-cut","bad-trailer-cut",
                                  "bad-length","bad-crc","bad-version","bad-empty-data"};
    if (argc == 1) { canonical(); sequence(); boundary(); return 0; }
    if (argc == 2) {
        for (size_t i = 0; i < sizeof names / sizeof names[0]; ++i)
            if (!strcmp(argv[1], names[i])) negative(101 + (int)i);
    }
    fputs("usage: record [bad-header-cut|bad-payload-cut|bad-trailer-cut|bad-length|bad-crc|bad-version|bad-empty-data]\n", stderr);
    return 2;
}
