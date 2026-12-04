#define _GNU_SOURCE
#include "locks.h"
#include <linux/futex.h>
#include <sys/syscall.h>
#include <unistd.h>

/* TODO: cài đặt. Gợi ý futex:
 *   syscall(SYS_futex, addr, FUTEX_WAIT_PRIVATE, expected, NULL, NULL, 0);
 *   syscall(SYS_futex, addr, FUTEX_WAKE_PRIVATE, 1, NULL, NULL, 0);
 */
void spin_init(spin_t *l) { (void) l; }
void spin_lock(spin_t *l) { (void) l; }
void spin_unlock(spin_t *l) { (void) l; }
void ttas_init(ttas_t *l) { (void) l; }
void ttas_lock(ttas_t *l) { (void) l; }
void ttas_unlock(ttas_t *l) { (void) l; }
void ticket_init(ticket_t *l) { (void) l; }
void ticket_lock(ticket_t *l) { (void) l; }
void ticket_unlock(ticket_t *l) { (void) l; }
void fmutex_init(fmutex_t *l) { (void) l; }
void fmutex_lock(fmutex_t *l) { (void) l; }
void fmutex_unlock(fmutex_t *l) { (void) l; }
