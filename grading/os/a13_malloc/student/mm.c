#include "mm.h"
#include "memlib.h"
#include <string.h>

/* TODO: header/footer, free list, first fit / best fit / segregated list, tách & gộp khối. */
int mm_init(void) { return 0; }
void *mm_malloc(size_t size) { (void) size; return NULL; }
void mm_free(void *ptr) { (void) ptr; }
void *mm_realloc(void *ptr, size_t size) { (void) ptr; (void) size; return NULL; }
