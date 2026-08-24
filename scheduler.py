"""
Constructive scheduler for the Placement Week Scheduler.

APPROACH (deliberately not a black-box solver -- see README for why):
A priority-ordered greedy with explicit, defensible ordering rules, so every
assignment (and every failure) can be explained in one sentence during defense.

Ordering rules (the policy you're expected to defend):
  1. Process day by day (companies never span days in this model).
  2. Within a day, process companies by ASCENDING SLACK first.
     slack = (panel-minutes available) / (minutes actually demanded)
     A company with slack close to 1.0 has almost no room to be squeezed --
     if it doesn't get first pick of rooms/panel-minutes, it becomes infeasible.
     A company with huge slack (e.g. a niche company with 1 panel and 15
     students) can absorb being scheduled later.
  3. Within a company, process students by DESCENDING "shortlist count" --
     i.e. students on the most other companies' lists go first. These are the
     most constrained students (most likely to have a scheduling clash), so
     giving them first choice of slot for THIS company reduces total clashes.
     CGPA (descending) is the tie-break.
  4. For a given interview, try every panel belonging to the company and pick
     whichever (panel, room, time) triple gives the EARLIEST feasible start,
     to minimize student waiting time.

Resources tracked as non-overlapping busy-interval lists per entity
(panel / student / room), so gaps left by earlier scheduling can still be
filled -- this is not a naive "next free slot only" bump allocator.
"""

import bisect
from models import (
    Interview, DAY_LENGTH_MIN, DAY_START_MIN, clock_str,
)


def is_free(busy, t, duration):
    end = t + duration
    for (s, e) in busy:
        if t < e and s < end:
            return False
    return True


def add_busy(busy, t, duration):
    bisect.insort(busy, (t, t + duration))


def candidate_times(busy_lists, start, latest_start):
    """Union of interval boundaries from all relevant busy lists, ascending,
    restricted to [start, latest_start]. These are the only times worth
    trying -- a feasible slot always begins at start or right after some
    other interval ends."""
    candidates = {start}
    for busy in busy_lists:
        for (s, e) in busy:
            if start <= e <= latest_start:
                candidates.add(e)
    return sorted(candidates)


class Scheduler:
    def __init__(self, dataset):
        self.ds = dataset
        # busy interval trackers, keyed by day so slots don't leak across days
        self.panel_busy = {}   # (day, panel_id) -> list[(s,e)]
        self.student_busy = {}  # (day, student_id) -> list[(s,e)]
        self.room_busy = {}    # (day, room_id) -> list[(s,e)]
        self.log = []          # human-readable assignment/infeasibility log

    def _busy(self, table, key):
        return table.setdefault(key, [])

    def _company_slack(self, company):
        available = company.num_panels * (DAY_LENGTH_MIN - company.arrival_delay_min)
        demanded = company.shortlist_size * company.interview_duration_min
        if demanded == 0:
            return float("inf")
        return available / demanded

    def _students_for_company(self, company_id):
        return [s for s in self.ds.students.values() if company_id in s.shortlisted_by and not s.withdrawn]

    def run(self):
        companies_by_day = {}
        for c in self.ds.companies.values():
            companies_by_day.setdefault(c.day_index, []).append(c)

        for day, companies in sorted(companies_by_day.items()):
            day_start = day * DAY_LENGTH_MIN
            day_end = day_start + DAY_LENGTH_MIN
            companies_sorted = sorted(companies, key=lambda c: self._company_slack(c))

            for company in companies_sorted:
                if not company.active if hasattr(company, "active") else False:
                    continue
                effective_start = day_start + company.arrival_delay_min
                panels = [p for p in self.ds.panels.values()
                          if p.company_id == company.id and p.active]
                if not panels:
                    self._mark_company_infeasible(company, "no active panels")
                    continue

                students = self._students_for_company(company.id)
                students.sort(key=lambda s: (-len(s.shortlisted_by), -s.cgpa))

                for student in students:
                    self._schedule_one(company, student, panels, day, effective_start, day_end)

    def _find_interview(self, company_id, student_id):
        for iv in self.ds.interviews.values():
            if iv.company_id == company_id and iv.student_id == student_id:
                return iv
        return None

    def _schedule_one(self, company, student, panels, day, effective_start, day_end):
        interview = self._find_interview(company.id, student.id)
        if interview is None:
            return
        duration = company.interview_duration_min
        latest_start = day_end - duration
        if latest_start < effective_start:
            interview.status = "infeasible"
            interview.reason = f"{company.name} has no time window left this day (arrival delay too large)"
            self.log.append(f"[INFEASIBLE] {interview.id}: {interview.reason}")
            return

        best = None  # (start_time, panel_id, room_id)
        room_ids = list(self.ds.rooms.keys())

        for panel in panels:
            pkey = (day, panel.id)
            skey = (day, student.id)
            panel_busy = self._busy(self.panel_busy, pkey)
            student_busy = self._busy(self.student_busy, skey)
            room_busies = [self._busy(self.room_busy, (day, r)) for r in room_ids]

            cands = candidate_times([panel_busy, student_busy] + room_busies,
                                     effective_start, latest_start)
            for t in cands:
                if not is_free(panel_busy, t, duration):
                    continue
                if not is_free(student_busy, t, duration):
                    continue
                room_found = None
                for r in room_ids:
                    if is_free(self._busy(self.room_busy, (day, r)), t, duration):
                        room_found = r
                        break
                if room_found:
                    if best is None or t < best[0]:
                        best = (t, panel.id, room_found)
                    break  # earliest feasible for this panel found; try next panel

        if best is None:
            interview.status = "infeasible"
            interview.reason = (
                f"No (room, panel, time) triple free within {company.name}'s window "
                f"({clock_str(effective_start)}-{clock_str(day_end)}) without clashing "
                f"student {student.id}'s other interviews or exceeding room/panel capacity"
            )
            self.log.append(f"[INFEASIBLE] {interview.id}: {interview.reason}")
            return

        t, panel_id, room_id = best
        interview.start_min = t
        interview.panel_id = panel_id
        interview.room_id = room_id
        interview.status = "scheduled"
        interview.reason = f"Assigned earliest available slot at {clock_str(t)} (panel {panel_id}, room {room_id})"

        add_busy(self.panel_busy[(day, panel_id)], t, duration)
        add_busy(self.student_busy[(day, student.id)], t, duration)
        add_busy(self.room_busy[(day, room_id)], t, duration)
        self.log.append(f"[OK] {interview.id}: {student.id} @ {company.name} -> {interview.reason}")

    def _mark_company_infeasible(self, company, reason):
        for s in self._students_for_company(company.id):
            iv = self._find_interview(company.id, s.id)
            if iv:
                iv.status = "infeasible"
                iv.reason = f"{company.name}: {reason}"

    # ---- reporting -----------------------------------------------------

    def summary(self):
        total = len(self.ds.interviews)
        scheduled = sum(1 for i in self.ds.interviews.values() if i.status == "scheduled")
        infeasible = sum(1 for i in self.ds.interviews.values() if i.status == "infeasible")
        by_company = {}
        for iv in self.ds.interviews.values():
            c = self.ds.companies[iv.company_id]
            d = by_company.setdefault(c.id, {"name": c.name, "total": 0, "scheduled": 0})
            d["total"] += 1
            if iv.status == "scheduled":
                d["scheduled"] += 1

        room_minutes_used = sum(iv.duration_min for iv in self.ds.interviews.values() if iv.status == "scheduled")
        room_minutes_available = len(self.ds.rooms) * DAY_LENGTH_MIN * 4  # 4 days
        wait_times = []
        # crude "wait time" proxy per student: gap between their first and last
        # interview on a day vs sum of durations (idle time between back-to-back slots)
        per_student_day = {}
        for iv in self.ds.interviews.values():
            if iv.status != "scheduled":
                continue
            day = iv.start_min // DAY_LENGTH_MIN
            per_student_day.setdefault((iv.student_id, day), []).append(iv)
        for key, ivs in per_student_day.items():
            ivs.sort(key=lambda x: x.start_min)
            if len(ivs) < 2:
                continue
            span = ivs[-1].end_min - ivs[0].start_min
            busy = sum(i.duration_min for i in ivs)
            wait_times.append(span - busy)
        avg_wait = sum(wait_times) / len(wait_times) if wait_times else 0

        return {
            "total_interviews": total,
            "scheduled": scheduled,
            "infeasible": infeasible,
            "pct_scheduled": round(100 * scheduled / total, 2) if total else 0,
            "room_utilization_pct": round(100 * room_minutes_used / room_minutes_available, 2),
            "avg_student_idle_min_per_multi_interview_day": round(avg_wait, 1),
            "by_company": by_company,
        }
