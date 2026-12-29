/* Shift the wall clock of a process to the simulated day. The offset (seconds, a double) is read from a small shared
 * file, so the recorder can move every clock on the desktop at once. Monotonic clocks and timers are not touched. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <fcntl.h>
#include <pthread.h>
#include <semaphore.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

static const volatile double *shared;
static int (*real_gettime)(clockid_t, struct timespec *);

__attribute__((constructor)) static void simclock_init(void) {
    const char *path = getenv("SIMCLOCK_FILE");
    real_gettime = dlsym(RTLD_NEXT, "clock_gettime");
    if (!path) return;
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return;
    void *p = mmap(NULL, sizeof(double), PROT_READ, MAP_SHARED, fd, 0);
    close(fd);
    if (p != MAP_FAILED) shared = p;
}

static void shift(struct timespec *ts, double by) {
    long long ns = ts->tv_nsec + (long long)(by * 1e9);
    long long s = ns / 1000000000LL, r = ns % 1000000000LL;
    if (r < 0) { r += 1000000000LL; s--; }
    ts->tv_sec += s; ts->tv_nsec = r;
}

int clock_gettime(clockid_t clock, struct timespec *ts) {
    if (!real_gettime) real_gettime = dlsym(RTLD_NEXT, "clock_gettime");
    int status = real_gettime(clock, ts);
    if (!status && shared && (clock == CLOCK_REALTIME || clock == CLOCK_REALTIME_COARSE)) shift(ts, *shared);
    return status;
}

int gettimeofday(struct timeval *restrict tv, void *restrict zone) {
    struct timespec ts;
    int status = clock_gettime(CLOCK_REALTIME, &ts);
    if (!status && tv) { tv->tv_sec = ts.tv_sec; tv->tv_usec = ts.tv_nsec / 1000; }
    return status;
}

time_t time(time_t *out) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    if (out) *out = ts.tv_sec;
    return ts.tv_sec;
}

/* Deadlines given in wall-clock time have to go back to the kernel's clock. Monotonic deadlines are small numbers. */
#define BACK(name, type)                                                                       \
    int name(type *a, const struct timespec *d) {                                              \
        static int (*real)(type *, const struct timespec *);                                   \
        if (!real) real = dlsym(RTLD_NEXT, #name);                                             \
        struct timespec t = *d;                                                                \
        if (shared && t.tv_sec > 1000000000) shift(&t, -*shared);                              \
        return real(a, &t);                                                                    \
    }
BACK(sem_timedwait, sem_t)
BACK(pthread_mutex_timedlock, pthread_mutex_t)

int pthread_cond_timedwait(pthread_cond_t *c, pthread_mutex_t *m, const struct timespec *d) {
    static int (*real)(pthread_cond_t *, pthread_mutex_t *, const struct timespec *);
    if (!real) real = dlvsym(RTLD_NEXT, "pthread_cond_timedwait", "GLIBC_2.3.2");
    if (!real) real = dlsym(RTLD_NEXT, "pthread_cond_timedwait");
    struct timespec t = *d;
    if (shared && t.tv_sec > 1000000000) shift(&t, -*shared);
    return real(c, m, &t);
}

/* ---- file dates. A file written during the recording carries the real time. The recorder keeps a journal of clock
 * settings, pairs of doubles (real time, offset) in the order they were made; the date of a file is moved by the offset
 * that was in force when it was written. The same file therefore always shows the same date. Older dates and dates that
 * were set on purpose lie outside the journal and are left alone. */
#include <sys/stat.h>
#include <sys/syscall.h>

static int journal = -2;

static void moved(struct timespec *ts) {
    if (journal == -2) {
        const char *path = getenv("SIMCLOCK_JOURNAL");
        journal = path ? open(path, O_RDONLY | O_CLOEXEC) : -1;
        if (journal >= 0 && journal < 100) { int up = fcntl(journal, F_DUPFD_CLOEXEC, 200); if (up >= 0) { close(journal); journal = up; } }
    }
    if (journal < 0) return;
    off_t size = lseek(journal, 0, SEEK_END);
    long n = size / 16, low = 0, high = n - 1;
    double t = ts->tv_sec + ts->tv_nsec / 1e9, e[2];
    if (n < 1 || pread(journal, e, 16, 0) != 16 || t < e[0]) return;
    struct timespec now; if (!real_gettime) real_gettime = dlsym(RTLD_NEXT, "clock_gettime");
    real_gettime(CLOCK_REALTIME, &now);
    if (ts->tv_sec > now.tv_sec + 1) return;
    while (low < high) {                                  /* the last entry that is not later than t */
        long mid = (low + high + 1) / 2;
        if (pread(journal, e, 16, mid * 16) != 16) return;
        if (e[0] <= t) low = mid; else high = mid - 1;
    }
    if (pread(journal, e, 16, low * 16) == 16) shift(ts, e[1]);
}

static int fix(int status, struct stat *s) {
    if (!status) { moved(&s->st_mtim); moved(&s->st_ctim); moved(&s->st_atim); }
    return status;
}
#define REAL(name, ...) ({ static int (*real)(__VA_ARGS__); if (!real) real = dlsym(RTLD_NEXT, name); real; })
int stat(const char *restrict p, struct stat *restrict s) { return fix(REAL("stat", const char *, struct stat *)(p, s), s); }
int lstat(const char *restrict p, struct stat *restrict s) { return fix(REAL("lstat", const char *, struct stat *)(p, s), s); }
int fstat(int f, struct stat *s) { return fix(REAL("fstat", int, struct stat *)(f, s), s); }
int fstatat(int d, const char *restrict p, struct stat *restrict s, int g) { return fix(REAL("fstatat", int, const char *, struct stat *, int)(d, p, s, g), s); }
int stat64(const char *restrict p, struct stat64 *restrict s) { return fix(REAL("stat64", const char *, struct stat *)(p, (struct stat *)s), (struct stat *)s); }
int lstat64(const char *restrict p, struct stat64 *restrict s) { return fix(REAL("lstat64", const char *, struct stat *)(p, (struct stat *)s), (struct stat *)s); }
int fstat64(int f, struct stat64 *s) { return fix(REAL("fstat64", int, struct stat *)(f, (struct stat *)s), (struct stat *)s); }
int fstatat64(int d, const char *restrict p, struct stat64 *restrict s, int g) { return fix(REAL("fstatat64", int, const char *, struct stat *, int)(d, p, (struct stat *)s, g), (struct stat *)s); }

static void movedx(struct statx_timestamp *x) {
    struct timespec t = {x->tv_sec, x->tv_nsec}; moved(&t); x->tv_sec = t.tv_sec; x->tv_nsec = t.tv_nsec;
}
int statx(int d, const char *restrict p, int g, unsigned m, struct statx *restrict s) {
    int status = REAL("statx", int, const char *, int, unsigned, struct statx *)(d, p, g, m, s);
    if (!status) { movedx(&s->stx_mtime); movedx(&s->stx_ctime); movedx(&s->stx_atime); movedx(&s->stx_btime); }
    return status;
}
