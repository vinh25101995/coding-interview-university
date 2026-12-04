"""A10 — B+Tree đa luồng (Java, toydb.btree)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from javarun import grade_java  # noqa: E402


def grade():
    return grade_java("Database A10 — B+Tree đa luồng", "btree", ["toydb.btree.ConcurrentBPlusTreeTest"])
