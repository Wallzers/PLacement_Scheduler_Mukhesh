"""
End-to-end pipeline: generate dataset -> build initial schedule -> run the
four disruption types as a demo -> export everything to JSON for the
coordinator dashboard.

Run: python3 main.py
"""

import json
import sys
from models import clock_str
from generator import generate_dataset
from scheduler import Scheduler
from replanner import Replanner


def export_state(ds, sched, path):
    data = {
        "meta": {"num_days": 4, "day_length_min": 480},
        "companies": [
            {
                "id": c.id, "name": c.name, "tier": c.tier.value,
                "cgpa_cutoff": c.cgpa_cutoff, "duration_min": c.interview_duration_min,
                "num_panels": c.num_panels, "day_index": c.day_index,
                "shortlist_size": c.shortlist_size, "arrival_delay_min": c.arrival_delay_min,
            }
            for c in ds.companies.values()
        ],
        "rooms": list(ds.rooms.keys()),
        "panels": [
            {"id": p.id, "company_id": p.company_id, "active": p.active}
            for p in ds.panels.values()
        ],
        "students": [
            {
                "id": s.id, "name": s.name, "branch": s.branch, "cgpa": s.cgpa,
                "shortlisted_by": s.shortlisted_by, "withdrawn": s.withdrawn,
            }
            for s in ds.students.values()
        ],
        "interviews": [
            {
                "id": iv.id, "student_id": iv.student_id, "company_id": iv.company_id,
                "panel_id": iv.panel_id, "room_id": iv.room_id,
                "start_min": iv.start_min, "duration_min": iv.duration_min,
                "status": iv.status, "reason": iv.reason,
            }
            for iv in ds.interviews.values()
        ],
        "summary": sched.summary(),
    }
    with open(path, "w") as f:
        json.dump(data, f)
    return data


def print_summary(label, summary):
    print(f"\n=== {label} ===")
    print(f"Scheduled: {summary['scheduled']}/{summary['total_interviews']} "
          f"({summary['pct_scheduled']}%)")
    print(f"Room utilization: {summary['room_utilization_pct']}%")
    print(f"Avg student idle time (multi-interview days): "
          f"{summary['avg_student_idle_min_per_multi_interview_day']} min")


def print_replan(result):
    print(f"\n--- REPLAN: {result.disruption} ---")
    print(f"Directly bumped: {result.directly_bumped} | "
          f"Total churned: {result.churned} | Churn ratio: {result.churn_ratio}")
    if result.newly_infeasible:
        print(f"Newly infeasible ({len(result.newly_infeasible)}): "
              f"{', '.join(result.newly_infeasible[:10])}"
              f"{' ...' if len(result.newly_infeasible) > 10 else ''}")
    print(f"Students to notify: {len(result.students_to_notify)} | "
          f"Companies to notify: {len(result.companies_to_notify)}")
    for d in result.diffs[:5]:
        print(f"  {d.interview_id} ({d.student_id} @ {d.company_id}): "
              f"{d.before['start']}/{d.before['room_id']} -> "
              f"{d.after['start']}/{d.after['room_id']}  [{d.reason}]")
    if len(result.diffs) > 5:
        print(f"  ... and {len(result.diffs) - 5} more (see diffs list)")


def main():
    print("Generating dataset (800 students, 35 companies, 20 rooms, 4 days)...")
    ds = generate_dataset()

    print("Building initial schedule...")
    sched = Scheduler(ds)
    sched.run()
    base_summary = sched.summary()
    print_summary("INITIAL SCHEDULE", base_summary)

    export_state(ds, sched, "schedule_initial.json")

    # ---- Demo defense scenario: combined disruption -----------------
    # "The biggest Day-1 recruiter is 3 hours late, one of its panels
    # dropped, and 15 students just withdrew" -- the exact style of
    # scenario the brief says will be injected live.
    rp = Replanner(ds, sched)

    day1_companies = [c for c in ds.companies.values() if c.day_index == 0]
    biggest = max(day1_companies, key=lambda c: c.shortlist_size)
    print(f"\n\n########## LIVE DISRUPTION DEMO ##########")
    print(f"Target company: {biggest.name} (Day 1, shortlist {biggest.shortlist_size})")

    r1 = rp.company_late(biggest.id, 180)
    print_replan(r1)

    biggest_panels = [p for p in ds.panels.values() if p.company_id == biggest.id and p.active]
    if biggest_panels:
        r2 = rp.panel_dropped(biggest_panels[0].id)
        print_replan(r2)

    import random
    rng = random.Random(7)
    withdrawing = rng.sample(
        [s.id for s in ds.students.values() if s.shortlisted_by and not s.withdrawn], 15)
    total_bumped = total_churned = 0
    for sid in withdrawing:
        r3 = rp.student_withdraws(sid)
        total_bumped += r3.directly_bumped
        total_churned += r3.churned
    print(f"\n--- REPLAN: 15 students withdrew ---")
    print(f"Directly bumped (combined): {total_bumped} | Total churned (combined): {total_churned}")

    final_summary = sched.summary()
    print_summary("FINAL STATE AFTER COMBINED DISRUPTION", final_summary)

    export_state(ds, sched, "schedule_final.json")
    print("\nExported schedule_initial.json and schedule_final.json")


if __name__ == "__main__":
    main()
