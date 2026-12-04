/* Bơm "spurious wakeup" (POSIX cho phép): 1/4 số lần pthread_cond_wait trả về ngay mà không ai signal.
 * Code đúng (chờ trong vòng while) không bị ảnh hưởng; code dùng if sẽ lộ lỗi. */
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
int __real_pthread_cond_wait(pthread_cond_t *c, pthread_mutex_t *m);
static __thread unsigned seed = 12345;
int __wrap_pthread_cond_wait(pthread_cond_t *c, pthread_mutex_t *m) {
    seed = seed * 1103515245u + 12345u;
    if ((seed >> 16) % 4 == 0) { pthread_mutex_unlock(m); sched_yield(); pthread_mutex_lock(m); return 0; }
    return __real_pthread_cond_wait(c, m);
}
