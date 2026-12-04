#include "monitor.h"
#include <pthread.h>
#include <stdlib.h>

/* TODO: định nghĩa struct bbuf, struct rwlock, struct barrier và cài các hàm. */
bbuf_t *bb_create(int capacity) { (void) capacity; return NULL; }
void bb_put(bbuf_t *b, long v) { (void) b; (void) v; }
int bb_get(bbuf_t *b, long *out) { (void) b; (void) out; return -1; }
void bb_close(bbuf_t *b) { (void) b; }
void bb_destroy(bbuf_t *b) { (void) b; }
rwlock_t *rw_create(void) { return NULL; }
void rw_rlock(rwlock_t *l) { (void) l; }
void rw_runlock(rwlock_t *l) { (void) l; }
void rw_wlock(rwlock_t *l) { (void) l; }
void rw_wunlock(rwlock_t *l) { (void) l; }
void rw_destroy(rwlock_t *l) { (void) l; }
barrier_t *bar_create(int n) { (void) n; return NULL; }
void bar_wait(barrier_t *b) { (void) b; }
void bar_destroy(barrier_t *b) { (void) b; }
