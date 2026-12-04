"""A0 — Trắc nghiệm lý thuyết Database (24 câu, theo các chương Database.md)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import ONE_OF, grade_quiz  # noqa: E402

KEY = "C B B D C A A B B A D D D B B A B C C A D C B B"
KEY = [(f"q{i + 1:02d}", ONE_OF(k), 1) for i, k in enumerate(KEY.split())]


def grade():
    return grade_quiz("Database A0 — Trắc nghiệm lý thuyết", os.path.dirname(os.path.abspath(__file__)), KEY)
