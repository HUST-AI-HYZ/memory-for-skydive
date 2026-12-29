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
