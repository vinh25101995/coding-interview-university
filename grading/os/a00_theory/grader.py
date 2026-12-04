"""A0 — Trắc nghiệm lý thuyết OS (24 câu, theo các chương OS.md)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import ONE_OF, grade_quiz  # noqa: E402

KEY = "A B C A C A D C A A B D A C A C D B A D D C A A"
KEY = [(f"q{i + 1:02d}", ONE_OF(k), 1) for i, k in enumerate(KEY.split())]


def grade():
    return grade_quiz("OS A0 — Trắc nghiệm lý thuyết", os.path.dirname(os.path.abspath(__file__)), KEY)
