"""A9 — Bloom filter (Java, toydb.bloom)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from javarun import grade_java  # noqa: E402


def grade():
    return grade_java("Database A9 — Bloom filter", "bloom", ["toydb.bloom.BloomFilterTest"])
