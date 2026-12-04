"""A9 — Bài tính scheduling (FCFS, SJF, SRTF, RR)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from quiz import NUM, ONE_OF, SEQ, grade_quiz  # noqa: E402

KEY = [
    ("fcfs.avg_waiting", NUM(8.75), 1), ("fcfs.avg_turnaround", NUM(15.25), 1),
    ("sjf.gantt", SEQ("P1", "P2", "P4", "P3"), 1), ("sjf.avg_waiting", NUM(7.75), 1), ("sjf.avg_turnaround", NUM(14.25), 1),
    ("srtf.gantt", SEQ("P1", "P2", "P4", "P1", "P3"), 2), ("srtf.avg_waiting", NUM(6.5), 1), ("srtf.avg_turnaround", NUM(13), 1),
    ("rr4.gantt", SEQ("P1", "P2", "P3", "P4", "P1", "P3", "P4", "P3"), 2), ("rr4.avg_waiting", NUM(11.75), 1),
    ("rr4.avg_turnaround", NUM(18.25), 1), ("rr4.avg_response", NUM(4.5), 1),
    ("rr_huge_quantum_behaves_like", ONE_OF("fcfs", "fifo"), 1),
    ("four_jobs_100.fcfs_avg_turnaround", NUM(250), 1), ("four_jobs_100.rr1_avg_turnaround", NUM(398.5), 1),
    ("mlfq.interactive_job_level", ONE_OF("top", "highest", "cao nhất", "0"), 1),
    ("lottery.p_thread_250", NUM(0.625), 1), ("lottery.expected_runs_thread_50_of_1000", NUM(125), 1),
]


def grade():
    return grade_quiz("OS A9 — Scheduling", os.path.dirname(os.path.abspath(__file__)), KEY)
