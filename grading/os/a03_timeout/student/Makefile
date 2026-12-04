CC      ?= gcc
CFLAGS  ?= -std=c11 -O2 -g -Wall -Wextra -Werror -D_GNU_SOURCE

mytimeout: mytimeout.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f mytimeout
