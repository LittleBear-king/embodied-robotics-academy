#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct job {
    pthread_mutex_t lock;
    pthread_cond_t changed;
    bool entered;
    bool allowed_to_work;
    bool reported;
    bool allowed_to_exit;
    bool explicit_exit;
    int input;
    int result;
};

enum result_storage { caller_owned, worker_stack };

struct lifecycle {
    bool create_ok;
    bool observed_entry;
    bool reported_work;
    bool joined;
    bool owner_storage_alive;
    enum result_storage location;
};

static void check(int rc, const char *operation)
{
    if (rc != 0) {
        fprintf(stderr, "PTHREAD: %s: direct rc=%d\n", operation, rc);
        exit(70);
    }
}

static void require(bool ok, const char *message)
{
    if (!ok) {
        fprintf(stderr, "HARNESS: %s\n", message);
        exit(71);
    }
}

static void lock_job(struct job *job)
{
    check(pthread_mutex_lock(&job->lock), "mutex lock");
}

static void unlock_job(struct job *job)
{
    check(pthread_mutex_unlock(&job->lock), "mutex unlock");
}

static void wake(struct job *job)
{
    check(pthread_cond_broadcast(&job->changed), "condition broadcast");
}

static void wait_until(struct job *job, const bool *predicate)
{
    while (!*predicate)
        check(pthread_cond_wait(&job->changed, &job->lock), "condition wait");
}

static void *worker(void *data)
{
    struct job *job = data;
    lock_job(job);
    job->entered = true;
    wake(job);
    wait_until(job, &job->allowed_to_work);
    job->result = job->input + 8;
    job->reported = true;
    wake(job);
    wait_until(job, &job->allowed_to_exit);
    unlock_job(job);

    if (job->explicit_exit)
        pthread_exit(&job->result);
    return &job->result;
}

static bool owner_can_dispose(const struct lifecycle *record)
{
    return !record->create_ok || record->joined;
}

static bool may_read_returned_result(const struct lifecycle *record)
{
    return record->create_ok && record->joined && record->owner_storage_alive &&
           record->location == caller_owned;
}

static int run_worker(const char *mode)
{
    bool want_explicit = strcmp(mode, "pthread-exit") == 0;
    struct job job = { .explicit_exit = want_explicit, .input = 34 };
    struct lifecycle record = { .owner_storage_alive = true,
                                .location = caller_owned };
    pthread_attr_t cfg;
    check(pthread_mutex_init(&job.lock, NULL), "mutex init");
    check(pthread_cond_init(&job.changed, NULL), "condition init");
    check(pthread_attr_init(&cfg), "attribute init");
    check(pthread_attr_setdetachstate(&cfg, PTHREAD_CREATE_JOINABLE),
          "configure joinable");

    pthread_t id;
    lock_job(&job);
    int rc = pthread_create(&id, &cfg, worker, &job);
    check(rc, "create");
    record.create_ok = true;
    check(pthread_attr_destroy(&cfg), "attribute destroy after create");
    require(!job.entered && !job.reported && !owner_can_dispose(&record),
            "create succeeded before application entry evidence");
    wait_until(&job, &job.entered);
    record.observed_entry = true;
    require(!job.allowed_to_work && !job.reported,
            "entry observed before work was released");

    job.allowed_to_work = true;
    wake(&job);
    wait_until(&job, &job.reported);
    record.reported_work = true;
    require(record.observed_entry && record.reported_work && !job.allowed_to_exit &&
            !owner_can_dispose(&record) && !may_read_returned_result(&record),
            "reported work cannot substitute for successful join");

    job.allowed_to_exit = true;
    wake(&job);
    unlock_job(&job);

    void *answer = NULL;
    check(pthread_join(id, &answer), "join");
    record.joined = true;
    require(record.observed_entry && record.reported_work &&
            owner_can_dispose(&record) && may_read_returned_result(&record),
            "join did not close the expected local lifecycle");
    require(answer == &job.result && *(const int *)answer == 42,
            "wrong caller-owned return object");
    check(pthread_cond_destroy(&job.changed), "condition destroy after join");
    check(pthread_mutex_destroy(&job.lock), "mutex destroy after join");
    record.owner_storage_alive = false;
    require(!may_read_returned_result(&record), "owner release must retire result");

    if (strcmp(mode, "--bad-create") == 0) {
        puts("REJECT create-is-entry: create returned zero while application entry was still unconfirmed");
        return 241;
    }
    if (strcmp(mode, "--bad-report") == 0) {
        puts("REJECT report-is-join: work notice arrived while the live worker still waited at its exit gate");
        return 242;
    }
    if (want_explicit)
        puts("PASS pthread-exit: explicit pthread_exit supplied the caller-owned value 42 through join");
    else
        puts("PASS return: create, entry, work report, final release, join=42 and destroy stayed distinct");
    return 0;
}

static int model(bool negative)
{
    const int synthetic_create_rc = EAGAIN;
    struct lifecycle record = { .create_ok = synthetic_create_rc == 0,
                                .owner_storage_alive = true,
                                .location = caller_owned };
    require(owner_can_dispose(&record) && !may_read_returned_result(&record),
            "failed creation should not fabricate a join obligation");
    record.create_ok = true;
    record.observed_entry = true;
    record.reported_work = true;
    require(!owner_can_dispose(&record) && !may_read_returned_result(&record),
            "live caller allocation not yet eligible for reclamation");
    record.joined = true;
    require(may_read_returned_result(&record), "caller storage ought to survive join");
    record.location = worker_stack;
    require(!may_read_returned_result(&record), "join cannot extend worker stack lifetime");
    record.location = caller_owned;
    record.owner_storage_alive = false;
    require(!may_read_returned_result(&record), "retired caller owner must not be read");
    if (negative) {
        puts("REJECT join-saves-stack: synthetic worker-stack result is rejected, no dangling pointer was created");
        return 243;
    }
    puts("PASS lifecycle-model: failed create owns no join; successful join does not extend storage lifetime");
    return 0;
}

static int attributes(bool negative)
{
    pthread_attr_t cfg;
    check(pthread_attr_init(&cfg), "attribute init");
    int bad = 0;
    while (bad == PTHREAD_CREATE_JOINABLE || bad == PTHREAD_CREATE_DETACHED)
        ++bad;
    errno = EDOM;
    int rc = pthread_attr_setdetachstate(&cfg, bad);
    int saved_errno = errno;
    check(pthread_attr_destroy(&cfg), "attribute destroy");
    require(rc == EINVAL && saved_errno == EDOM,
            "invalid detach attribute must yield direct EINVAL, not errno");
    if (negative) {
        puts("REJECT errno-is-pthread-rc: direct EINVAL differs from the EDOM sentinel");
        return 244;
    }
    puts("PASS error-code: valid attribute object rejected an invalid setting with direct EINVAL");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2)
        return 64;
    const char *mode = argv[1];
    if (strcmp(mode, "return") == 0 || strcmp(mode, "pthread-exit") == 0 ||
        strcmp(mode, "--bad-create") == 0 || strcmp(mode, "--bad-report") == 0)
        return run_worker(mode);
    if (strcmp(mode, "lifecycle-model") == 0 || strcmp(mode, "--bad-lifetime") == 0)
        return model(strcmp(mode, "--bad-lifetime") == 0);
    if (strcmp(mode, "error-code") == 0 || strcmp(mode, "--bad-errno") == 0)
        return attributes(strcmp(mode, "--bad-errno") == 0);
    return 64;
}
