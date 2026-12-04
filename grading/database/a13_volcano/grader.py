"""A13 — Volcano query engine (Java, toydb.exec)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from javarun import grade_java  # noqa: E402


def grade():
    return grade_java("Database A13 — Volcano", "exec", ["toydb.exec.VolcanoTest"])
