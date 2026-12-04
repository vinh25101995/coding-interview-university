#include "memlib.h"
#include <errno.h>
#include <stdio.h>
#include <sys/mman.h>
#define MAX_HEAP (64u << 20)
static char *start, *brk_;
void mem_init(void) { start = mmap(NULL, MAX_HEAP, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); brk_ = start; }
void mem_reset(void) { brk_ = start; }
void *mem_sbrk(intptr_t incr) { if (incr < 0 || (size_t) (brk_ - start) + (size_t) incr > MAX_HEAP) { errno = ENOMEM; return (void *) -1; } char *old = brk_; brk_ += incr; return old; }
void *mem_heap_lo(void) { return start; }
void *mem_heap_hi(void) { return brk_ - 1; }
size_t mem_heapsize(void) { return (size_t) (brk_ - start); }
