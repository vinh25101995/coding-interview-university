# Giữ tên target `words` (bắt buộc) và `words_mt` (bản đa luồng, tuỳ chọn — có thì được thêm điểm).
CC      ?= gcc
CFLAGS  ?= -std=c11 -O2 -g -Wall -Wextra -Werror -D_GNU_SOURCE
LDFLAGS ?= -pthread

all: words

words: words.c list.c list.h
	$(CC) $(CFLAGS) -o $@ words.c list.c $(LDFLAGS)

words_mt: words_mt.c list.c list.h
	$(CC) $(CFLAGS) -o $@ words_mt.c list.c $(LDFLAGS)

clean:
	rm -f words words_mt
