"""A12 — Ba thuật toán join (Java, toydb.join)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from javarun import grade_java  # noqa: E402


def grade():
    return grade_java("Database A12 — Join", "join", ["toydb.join.JoinsTest"])
