#define _GNU_SOURCE
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

enum { head_size = 2, body_max = 12, frame_max = 3,
       payload_max = 20, wire_max = 24, read_max = 8 };
enum outcome { active, complete_stream, eof_header, eof_body, frame_length,
               total_payload, total_frames, total_wire };

struct frame {
    size_t size;
    unsigned char data[body_max];
};

struct parser {
    enum outcome outcome;
    unsigned char head[head_size], body[body_max];
    size_t head_used, body_used, wanted, frames, payload, inspected;
    bool in_body;
    struct frame log[frame_max];
};

struct receipt {
    struct parser parsed;
    bool transport_eof;
    size_t received;
};

static void error(const char *api)
{
    perror(api);
    exit(70);
}

static void need(bool good, const char *reason)
{
    if (!good) {
        fprintf(stderr, "HARNESS: %s\n", reason);
        exit(71);
    }
}

static void keep_frame(struct parser *p)
{
    need(p->frames < frame_max && p->wanted <= body_max &&
         p->body_used == p->wanted && p->payload <= payload_max - p->wanted,
         "validated frame exceeded internal bounds");
    struct frame *f = &p->log[p->frames++];
    f->size = p->wanted;
    if (f->size != 0)
        memcpy(f->data, p->body, f->size);
    p->payload += p->wanted;
    p->in_body = false;
    p->head_used = p->body_used = p->wanted = 0;
}

static void feed(struct parser *p, const unsigned char *data, size_t n)
{
    for (size_t i = 0; i < n && p->outcome == active; ++i) {
        if (p->inspected == wire_max) {
            p->outcome = total_wire;
            break;
        }
        ++p->inspected;
        if (!p->in_body) {
            p->head[p->head_used++] = data[i];
            if (p->head_used != head_size)
                continue;
            p->wanted = (size_t)p->head[0] * 256U + p->head[1];
            if (p->wanted > body_max)
                p->outcome = frame_length;
            else if (p->frames == frame_max)
                p->outcome = total_frames;
            else if (p->wanted > payload_max - p->payload)
                p->outcome = total_payload;
            else if (p->wanted == 0)
                keep_frame(p);
            else
                p->in_body = true;
        } else {
            p->body[p->body_used++] = data[i];
            if (p->body_used == p->wanted)
                keep_frame(p);
        }
    }
}

static void finish(struct parser *p)
{
    if (p->outcome == active) {
        if (p->in_body)
            p->outcome = eof_body;
        else if (p->head_used != 0)
            p->outcome = eof_header;
        else
            p->outcome = complete_stream;
    }
}

static void put_fixture(int fd, const unsigned char *source, size_t n)
{
    size_t offset = 0;
    while (offset < n) {
        ssize_t count = send(fd, source + offset, n - offset,
                             MSG_NOSIGNAL | MSG_DONTWAIT);
        if (count < 0 && errno == EINTR)
            continue;
        if (count < 0)
            error("send fixture");
        need(count > 0, "positive fixture send did not advance");
        offset += (size_t)count;
    }
    if (shutdown(fd, SHUT_WR) < 0)
        error("shutdown own fixture writer");
}

static struct receipt run(const unsigned char *source, size_t length,
                          const size_t *cuts, size_t cut_count)
{
    need(length <= 32, "only tiny owned fixture inputs");
    int ends[2];
    if (socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, ends) < 0)
        error("local socketpair");
    put_fixture(ends[0], source, length);

    struct receipt out = {0};
    size_t index = 0;
    while (out.parsed.outcome == active) {
        bool scheduled = index < cut_count;
        size_t request = scheduled ? cuts[index++] : read_max;
        need(request > 0 && request <= read_max, "fixed receive bound");
        unsigned char data[read_max];
        ssize_t n;
        do {
            n = recv(ends[1], data, request, MSG_WAITALL);
        } while (n < 0 && errno == EINTR);
        if (n < 0)
            error("recv fixture");
        need(!scheduled || (size_t)n == request, "preloaded split fixture changed");
        if (n == 0) {
            out.transport_eof = true;
            finish(&out.parsed);
            break;
        }
        out.received += (size_t)n;
        feed(&out.parsed, data, (size_t)n);
    }
    if (close(ends[0]) < 0 || close(ends[1]) < 0)
        error("close only owned fixture descriptors");
    return out;
}

static bool is_frame(const struct parser *p, size_t index,
                     const char *bytes, size_t n)
{
    return index < p->frames && p->log[index].size == n &&
           (n == 0 || memcmp(p->log[index].data, bytes, n) == 0);
}

static int reassembly(bool negative)
{
    const unsigned char wire[] = {0, 3, 'A', 'B', 'C', 0, 0, 0, 4, 'D', 'E', 'F', 'G'};
    const size_t cuts[] = {1, 2, 6, 4};
    struct receipt r = run(wire, sizeof wire, cuts, sizeof cuts / sizeof *cuts);
    need(r.transport_eof && r.parsed.outcome == complete_stream &&
         r.received == sizeof wire && r.parsed.inspected == sizeof wire &&
         r.parsed.frames == 3 && r.parsed.payload == 7 &&
         is_frame(&r.parsed, 0, "ABC", 3) && is_frame(&r.parsed, 1, "", 0) &&
         is_frame(&r.parsed, 2, "DEFG", 4), "reassembly and empty frame evidence");
    if (negative) {
        puts("REJECT read-is-record: read sizes 1/2/6/4 reconstructed ABC, an empty frame and DEFG");
        return 241;
    }
    puts("PASS reassembly: split headers and coalesced records produced three frames including a distinct empty frame");
    return 0;
}

static int tails(bool negative)
{
    const unsigned char one[] = {0};
    const unsigned char short_body[] = {0, 3, 'A', 'B'};
    struct receipt h = run(one, sizeof one, NULL, 0);
    struct receipt b = run(short_body, sizeof short_body, NULL, 0);
    need(h.transport_eof && h.parsed.outcome == eof_header && h.parsed.head_used == 1 &&
         b.transport_eof && b.parsed.outcome == eof_body && b.parsed.body_used == 2 &&
         h.parsed.frames == 0 && b.parsed.frames == 0, "true EOF branches must remain distinct");
    if (negative) {
        puts("REJECT EOF-accepts-tail: transport EOF was real, but incomplete header and body both refused completion");
        return 242;
    }
    puts("PASS eof-branches: incomplete header and incomplete body got different outcomes after true EOF");
    return 0;
}

static int fixed_bound(bool negative)
{
    const unsigned char good[] = {0, 12, 'a','b','c','d','e','f','g','h','i','j','k','l'};
    const unsigned char too_large[] = {0, 13};
    struct receipt g = run(good, sizeof good, NULL, 0);
    struct receipt h = run(too_large, sizeof too_large, NULL, 0);
    need(g.transport_eof && g.parsed.outcome == complete_stream &&
         g.parsed.payload == body_max && is_frame(&g.parsed, 0, "abcdefghijkl", 12) &&
         !h.transport_eof && h.parsed.outcome == frame_length &&
         h.parsed.inspected == 2 && h.parsed.body_used == 0 && h.parsed.frames == 0,
         "frame bound must reject as soon as complete header is known");
    if (negative) {
        puts("REJECT wait-for-oversize-body: declared 13 was refused at header, before any body was copied");
        return 243;
    }
    puts("PASS frame-bound: exact twelve accepted; declared thirteen rejected from header alone");
    return 0;
}

static int budgets(int negative)
{
    const unsigned char zeros[] = {0,0, 0,0, 0,0, 0,0};
    const unsigned char aggregate[] = {0,12,'a','b','c','d','e','f','g','h','i','j','k','l', 0,9};
    const unsigned char wire_edge[] = {0,6,'a','b','c','d','e','f',
                                       0,6,'a','b','c','d','e','f',
                                       0,6,'a','b','c','d','e','f'};
    const unsigned char wire_over[] = {0,7,'a','b','c','d','e','f','g',
                                       0,7,'a','b','c','d','e','f','g',
                                       0,5,'a','b','c','d','e'};
    struct receipt z = run(zeros, sizeof zeros, NULL, 0);
    struct receipt a = run(aggregate, sizeof aggregate, NULL, 0);
    struct receipt e = run(wire_edge, sizeof wire_edge, NULL, 0);
    struct receipt w = run(wire_over, sizeof wire_over, NULL, 0);
    need(!z.transport_eof && z.parsed.outcome == total_frames &&
         z.parsed.frames == 3 && z.parsed.payload == 0, "zero frames need count budget");
    need(!a.transport_eof && a.parsed.outcome == total_payload &&
         a.parsed.frames == 1 && a.parsed.payload == 12 &&
         a.parsed.body_used == 0 && a.parsed.inspected == 16,
         "cumulative payload must be checked at header");
    need(e.transport_eof && e.parsed.outcome == complete_stream &&
         e.parsed.frames == 3 && e.parsed.inspected == wire_max &&
         !w.transport_eof && w.parsed.outcome == total_wire &&
         w.received == wire_max + 1 && w.parsed.inspected == wire_max &&
         w.parsed.frames == 2 && w.parsed.payload == 14 &&
         w.parsed.body_used == 4, "wire bound must be independent");
    if (negative == 244) {
        puts("REJECT empty-frames-are-free: three empty frames fit but a fourth exceeded the frame-count budget");
        return 244;
    }
    if (negative == 245) {
        puts("REJECT payload-budget-bounds-all-bytes: nineteen payload bytes passed body budget but headers exceeded wire budget");
        return 245;
    }
    if (negative == 246) {
        puts("REJECT individually-small-is-session-safe: declared 12 and 9 fit alone but exceeded cumulative body budget");
        return 246;
    }
    puts("PASS session-budgets: independent frame-count, cumulative body and wire limits verified");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "reassembly") == 0 || strcmp(mode, "--bad-chunks") == 0)
        return reassembly(strcmp(mode, "reassembly") != 0);
    if (strcmp(mode, "eof-branches") == 0 || strcmp(mode, "--bad-eof") == 0)
        return tails(strcmp(mode, "eof-branches") != 0);
    if (strcmp(mode, "frame-bound") == 0 || strcmp(mode, "--bad-header") == 0)
        return fixed_bound(strcmp(mode, "frame-bound") != 0);
    if (strcmp(mode, "session-budgets") == 0)
        return budgets(0);
    if (strcmp(mode, "--bad-empty-budget") == 0)
        return budgets(244);
    if (strcmp(mode, "--bad-wire") == 0)
        return budgets(245);
    if (strcmp(mode, "--bad-total") == 0)
        return budgets(246);
    return 64;
}
