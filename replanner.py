"""
Replanner: handles live disruptions with MINIMUM-DISTURBANCE local repair.

Design stance (the thing to defend in the live session):
A replan is NOT "rerun the scheduler." Rerunning from scratch is a fresh
constructive solve with no memory of the prior schedule, and even with the
same greedy rules, re-solving reassigns rooms/panels arbitrarily for
interviews that were never touched by the disruption -- because the greedy
processes companies/students in a fixed order and small input changes
(e.g. one company's arrival_delay) shift *everyone downstream* in the
candidate-time search.

Instead, the replanner:
  1. Identifies the DIRECTLY BUMPED set -- only the interviews that are
     literally invalidated by the disruption (room gone, panel gone,
     student gone, or now scheduled before the company arrives).
  2. Tries to re-place each bumped interview as close as possible to its
     ORIGINAL (room, panel, time) -- same slot if still valid, then same
     panel/room at the next free time, before falling back to a full search
     across all remaining resources.
  3. Never touches an interview that wasn't bumped. If a repair failed and
     must widen to a totally different panel/room/time, that's logged and
     still counts as "touched," but nothing outside the bumped set moves.

CHURN = count of interviews whose (room, panel, start_min) actually changed,
including cancellations. Directly-bumped = count of interviews immediately
invalidated by the raw disruption, before any repair attempt. A good replan
has churn close to directly-bumped -- if churn >> directly-bumped, the
repair strategy is leaking disturbance into unrelated interviews, which is
exactly the failure mode the assignment calls out ("moving 200 appointments
to fix a 2-hour delay").
"""

from dataclasses import dataclass, field
from models import DAY_LENGTH_MIN, clock_str
from scheduler import is_free, add_busy, candidate_times


@dataclass
class DiffEntry:
    interview_id: str
    student_id: str
    company_id: str
    before: dict
    after: dict
    reason: str


@dataclass
class ReplanResult:
    disruption: str
    directly_bumped: int
    churned: int = 0
    diffs: list = field(default_factory=list)
    newly_infeasible: list = field(default_factory=list)
    students_to_notify: set = field(default_factory=set)
    companies_to_notify: set = field(default_factory=set)

    @property
    def churn_ratio(self):
        if self.directly_bumped == 0:
            return 0.0
        return round(self.churned / self.directly_bumped, 2)

    def to_dict(self):
        return {
            "disruption": self.disruption,
            "directly_bumped": self.directly_bumped,
            "churned": self.churned,
            "churn_ratio": self.churn_ratio,
            "newly_infeasible": self.newly_infeasible,
            "students_to_notify": sorted(self.students_to_notify),
            "companies_to_notify": sorted(self.companies_to_notify),
            "diffs": [
                {
                    "interview_id": d.interview_id, "student_id": d.student_id,
                    "company_id": d.company_id, "before": d.before,
                    "after": d.after, "reason": d.reason,
                }
                for d in self.diffs
            ],
        }


class Replanner:
    def __init__(self, dataset, scheduler):
        self.ds = dataset
        self.sched = scheduler  # gives us panel_busy / student_busy / room_busy

    def _snapshot(self, iv):
        return {
            "room_id": iv.room_id, "panel_id": iv.panel_id,
            "start": clock_str(iv.start_min) if iv.start_min is not None else None,
            "status": iv.status,
        }

    def _remove_busy(self, iv, day):
        if iv.start_min is None:
            return
        dur = iv.duration_min
        for table, key in [
            (self.sched.panel_busy, (day, iv.panel_id)),
            (self.sched.student_busy, (day, iv.student_id)),
            (self.sched.room_busy, (day, iv.room_id)),
        ]:
            lst = table.get(key, [])
            interval = (iv.start_min, iv.start_min + dur)
            if interval in lst:
                lst.remove(interval)

    def _try_place(self, iv, day, effective_start, day_end, panel_ids, room_ids,
                    prefer_panel=None, prefer_room=None, prefer_time=None):
        """Attempt to place `iv` back on the grid. Tries the preferred
        (panel, room, time) first (keeps the diff minimal), then falls back
        to a full earliest-slot search across the given panel/room pool."""
        duration = iv.duration_min

        # fast path: exact same slot still valid?
        if prefer_panel in panel_ids and prefer_room in room_ids and prefer_time is not None:
            if prefer_time >= effective_start and prefer_time + duration <= day_end:
                pkey, skey, rkey = (day, prefer_panel), (day, iv.student_id), (day, prefer_room)
                if (is_free(self.sched._busy(self.sched.panel_busy, pkey), prefer_time, duration)
                        and is_free(self.sched._busy(self.sched.student_busy, skey), prefer_time, duration)
                        and is_free(self.sched._busy(self.sched.room_busy, rkey), prefer_time, duration)):
                    return prefer_time, prefer_panel, prefer_room

        # next: same panel/room, earliest free time from original point forward
        best = None
        search_panels = [prefer_panel] if prefer_panel in panel_ids else []
        search_panels += [p for p in panel_ids if p != prefer_panel]
        for panel_id in search_panels:
            pkey = (day, panel_id)
            skey = (day, iv.student_id)
            panel_busy = self.sched._busy(self.sched.panel_busy, pkey)
            student_busy = self.sched._busy(self.sched.student_busy, skey)
            room_busies = [self.sched._busy(self.sched.room_busy, (day, r)) for r in room_ids]
            cands = candidate_times([panel_busy, student_busy] + room_busies,
                                     effective_start, day_end - duration)
            for t in cands:
                if not is_free(panel_busy, t, duration):
                    continue
                if not is_free(student_busy, t, duration):
                    continue
                room_order = [prefer_room] if prefer_room in room_ids else []
                room_order += [r for r in room_ids if r != prefer_room]
                for r in room_order:
                    if is_free(self.sched._busy(self.sched.room_busy, (day, r)), t, duration):
                        if best is None or t < best[0]:
                            best = (t, panel_id, r)
                        break
                if best is not None and best[0] == t:
                    break  # earliest possible for this panel found
            if best is not None and panel_id == prefer_panel:
                break  # kept on preferred panel, good enough, stop searching
        return best

    def _commit(self, iv, day, t, panel_id, room_id, result: ReplanResult, reason: str, before: dict):
        dur = iv.duration_min
        add_busy(self.sched._busy(self.sched.panel_busy, (day, panel_id)), t, dur)
        add_busy(self.sched._busy(self.sched.student_busy, (day, iv.student_id)), t, dur)
        add_busy(self.sched._busy(self.sched.room_busy, (day, room_id)), t, dur)
        iv.start_min, iv.panel_id, iv.room_id = t, panel_id, room_id
        iv.status = "scheduled"
        iv.reason = reason
        after = self._snapshot(iv)
        if after != before:
            result.churned += 1
            result.diffs.append(DiffEntry(iv.id, iv.student_id, iv.company_id, before, after, reason))
            result.students_to_notify.add(iv.student_id)
            result.companies_to_notify.add(iv.company_id)

    def _mark_infeasible(self, iv, result: ReplanResult, reason: str, before: dict):
        iv.status = "infeasible"
        iv.start_min = iv.panel_id = iv.room_id = None
        iv.reason = reason
        after = self._snapshot(iv)
        result.churned += 1
        result.newly_infeasible.append(iv.id)
        result.diffs.append(DiffEntry(iv.id, iv.student_id, iv.company_id, before, after, reason))
        result.students_to_notify.add(iv.student_id)
        result.companies_to_notify.add(iv.company_id)

    # ---- disruption handlers -------------------------------------------

    def company_late(self, company_id, extra_delay_min):
        company = self.ds.companies[company_id]
        day = company.day_index
        day_start = day * DAY_LENGTH_MIN
        day_end = day_start + DAY_LENGTH_MIN
        old_delay = company.arrival_delay_min
        company.arrival_delay_min += extra_delay_min
        new_effective_start = day_start + company.arrival_delay_min

        result = ReplanResult(
            disruption=f"{company.name} arriving {extra_delay_min} min later "
                       f"(new arrival {clock_str(new_effective_start)})",
            directly_bumped=0,
        )

        affected = [iv for iv in self.ds.interviews.values()
                    if iv.company_id == company_id and iv.status == "scheduled"
                    and iv.start_min < new_effective_start]
        result.directly_bumped = len(affected)
        affected.sort(key=lambda iv: iv.start_min)  # preserve original relative order

        panel_ids = [p.id for p in self.ds.panels.values() if p.company_id == company_id and p.active]
        room_ids = list(self.ds.rooms.keys())

        for iv in affected:
            before = self._snapshot(iv)
            prefer_panel, prefer_room = iv.panel_id, iv.room_id
            self._remove_busy(iv, day)
            best = self._try_place(iv, day, new_effective_start, day_end, panel_ids, room_ids,
                                    prefer_panel=prefer_panel, prefer_room=prefer_room)
            if best:
                t, p, r = best
                self._commit(iv, day, t, p, r, result,
                             f"Re-slotted after {company.name}'s {extra_delay_min}-min delay "
                             f"(was {before['start']}, now {clock_str(t)})", before)
            else:
                self._mark_infeasible(
                    iv, result,
                    f"No slot left for {company.name} after {extra_delay_min}-min delay "
                    f"shrank the window to {clock_str(new_effective_start)}-{clock_str(day_end)}",
                    before)
        return result

    def panel_dropped(self, panel_id):
        panel = self.ds.panels[panel_id]
        panel.active = False
        company = self.ds.companies[panel.company_id]
        day = company.day_index
        day_start = day * DAY_LENGTH_MIN
        day_end = day_start + DAY_LENGTH_MIN
        effective_start = day_start + company.arrival_delay_min

        result = ReplanResult(disruption=f"Panel {panel_id} ({company.name}) dropped out",
                               directly_bumped=0)

        affected = [iv for iv in self.ds.interviews.values()
                    if iv.panel_id == panel_id and iv.status == "scheduled"]
        result.directly_bumped = len(affected)
        affected.sort(key=lambda iv: iv.start_min)

        remaining_panels = [p.id for p in self.ds.panels.values()
                             if p.company_id == company.id and p.active]
        room_ids = list(self.ds.rooms.keys())

        for iv in affected:
            before = self._snapshot(iv)
            prefer_room, prefer_time = iv.room_id, iv.start_min
            self._remove_busy(iv, day)
            best = self._try_place(iv, day, effective_start, day_end, remaining_panels, room_ids,
                                    prefer_panel=None, prefer_room=prefer_room, prefer_time=prefer_time)
            if best:
                t, p, r = best
                self._commit(iv, day, t, p, r, result,
                             f"Moved to panel {p} after {panel_id} dropped out "
                             f"(was {before['start']} on {panel_id}, now {clock_str(t)} on {p})", before)
            else:
                self._mark_infeasible(
                    iv, result,
                    f"No remaining panel/room combo at {company.name} could absorb this interview "
                    f"after {panel_id} dropped", before)
        return result

    def student_withdraws(self, student_id, backfill=True):
        student = self.ds.students[student_id]
        student.withdrawn = True

        result = ReplanResult(disruption=f"Student {student_id} withdrew (received offer)",
                               directly_bumped=0)

        own_interviews = [iv for iv in self.ds.interviews.values()
                           if iv.student_id == student_id and iv.status in ("scheduled", "infeasible")]
        result.directly_bumped = len(own_interviews)

        freed_slots = []  # (day, company_id, panel_id, room_id, time, duration) for possible backfill
        for iv in own_interviews:
            before = self._snapshot(iv)
            if iv.status == "scheduled":
                company = self.ds.companies[iv.company_id]
                day = company.day_index
                freed_slots.append((day, iv.company_id, iv.panel_id, iv.room_id,
                                     iv.start_min, iv.duration_min))
                self._remove_busy(iv, day)
            iv.status = "cancelled"
            iv.reason = "Student withdrew after receiving an offer"
            iv.start_min = iv.panel_id = iv.room_id = None
            result.churned += 1
            result.diffs.append(DiffEntry(iv.id, iv.student_id, iv.company_id, before,
                                           self._snapshot(iv), iv.reason))
            result.companies_to_notify.add(iv.company_id)
        result.students_to_notify.add(student_id)

        if backfill:
            self._backfill_freed_slots(freed_slots, result)
        return result

    def _backfill_freed_slots(self, freed_slots, result):
        """Opportunistic bonus pass: a withdrawal frees a real (room, panel,
        time) triple. If another student was marked infeasible for that same
        company purely for lack of room/panel capacity, try slotting them in.
        This never disturbs anyone already scheduled -- purely additive."""
        for day, company_id, panel_id, room_id, t, dur in freed_slots:
            candidates = [iv for iv in self.ds.interviews.values()
                          if iv.company_id == company_id and iv.status == "infeasible"
                          and iv.duration_min <= dur
                          and not self.ds.students[iv.student_id].withdrawn]
            if not candidates:
                continue
            # pick the highest-CGPA waiting student for this company as the
            # fairest use of a freed slot
            candidates.sort(key=lambda iv: -self.ds.students[iv.student_id].cgpa)
            iv = candidates[0]
            skey = (day, iv.student_id)
            if not is_free(self.sched._busy(self.sched.student_busy, skey), t, iv.duration_min):
                continue
            before = self._snapshot(iv)
            self._commit(iv, day, t, panel_id, room_id, result,
                         f"Backfilled into slot freed by a withdrawal at {self.ds.companies[company_id].name}",
                         before)

    def room_unavailable(self, room_id, day):
        result = ReplanResult(disruption=f"Room {room_id} unavailable for the rest of Day{day+1}",
                               directly_bumped=0)
        day_start = day * DAY_LENGTH_MIN
        day_end = day_start + DAY_LENGTH_MIN

        affected = [iv for iv in self.ds.interviews.values()
                    if iv.room_id == room_id and iv.status == "scheduled"
                    and day_start <= iv.start_min < day_end]
        result.directly_bumped = len(affected)
        affected.sort(key=lambda iv: iv.start_min)

        other_rooms = [r for r in self.ds.rooms if r != room_id]

        for iv in affected:
            before = self._snapshot(iv)
            company = self.ds.companies[iv.company_id]
            effective_start = day_start + company.arrival_delay_min
            panel_ids = [p.id for p in self.ds.panels.values()
                         if p.company_id == company.id and p.active]
            prefer_panel, prefer_time = iv.panel_id, iv.start_min
            self._remove_busy(iv, day)
            best = self._try_place(iv, day, effective_start, day_end, panel_ids, other_rooms,
                                    prefer_panel=prefer_panel, prefer_room=None, prefer_time=prefer_time)
            if best:
                t, p, r = best
                self._commit(iv, day, t, p, r, result,
                             f"Moved to room {r} after {room_id} became unavailable "
                             f"(was {before['start']} in {room_id}, now {clock_str(t)} in {r})", before)
            else:
                self._mark_infeasible(
                    iv, result, f"No other room free at the required time after {room_id} went down", before)
        return result
