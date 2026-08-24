"""
Core data model for the Placement Week Scheduler.

Design notes:
- Time is modeled as integer minutes since placement-week start (t=0 = Day1 09:00).
  This avoids datetime friction while keeping arithmetic trivial for slot math.
- Every entity has a stable string ID so diffs/logs can reference them cheaply.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


DAY_START_MIN = 9 * 60      # 09:00
DAY_END_MIN = 17 * 60       # 17:00
DAY_LENGTH_MIN = DAY_END_MIN - DAY_START_MIN   # 8 hours/day
NUM_DAYS = 4


def day_of(t: int) -> int:
    """Which placement-week day (0-indexed) a timestamp falls on.
    A timestamp sitting exactly on a day boundary (e.g. day_end) is
    reported as the END of the previous day, not the start of the next --
    otherwise "17:00 today" misleadingly displays as "09:00 tomorrow"."""
    if t > 0 and t % DAY_LENGTH_MIN == 0:
        return t // DAY_LENGTH_MIN - 1
    return t // DAY_LENGTH_MIN


def clock_str(t: int) -> str:
    """Render an absolute minute offset as 'DayN HH:MM'."""
    d = day_of(t)
    minute_in_day = t - d * DAY_LENGTH_MIN
    hh = DAY_START_MIN // 60 + minute_in_day // 60
    mm = minute_in_day % 60
    return f"Day{d + 1} {hh:02d}:{mm:02d}"


class Tier(Enum):
    """Priority tier — used both for data generation flavor and for
    scheduler/replanner tie-breaking (who bends first when things don't fit)."""
    MASS_RECRUITER = "mass_recruiter"    # Day-1 heavy hitters, huge shortlists
    CORE = "core"                        # solid mid-tier recruiters
    NICHE = "niche"                      # small, high-bar, low-volume


@dataclass
class Room:
    id: str
    capacity_panels: int = 1  # rooms host one panel-interview at a time in this model


@dataclass
class Panel:
    id: str
    company_id: str
    # Panels belong to a company and interview sequentially; a panel dropping
    # out mid-day is one of the four disruption types.
    active: bool = True


@dataclass
class Company:
    id: str
    name: str
    tier: Tier
    cgpa_cutoff: float
    interview_duration_min: int      # per-student slot length for this company
    num_panels: int
    day_index: int                   # 0..3, which day this company is on-site
    shortlist_size: int              # how many students they shortlisted (derived, stored for reporting)
    arrival_delay_min: int = 0       # 0 unless a "late arrival" disruption is injected


@dataclass
class Student:
    id: str
    name: str
    branch: str
    cgpa: float
    shortlisted_by: list = field(default_factory=list)  # list[company_id]
    withdrawn: bool = False


@dataclass
class Interview:
    """One (student, company) interview that needs a (room, panel, start_time)."""
    id: str
    student_id: str
    company_id: str
    panel_id: Optional[str] = None
    room_id: Optional[str] = None
    start_min: Optional[int] = None
    duration_min: int = 0
    status: str = "unscheduled"   # unscheduled | scheduled | infeasible | cancelled
    reason: str = ""              # human-readable why (assignment reason OR infeasibility reason)

    @property
    def end_min(self) -> Optional[int]:
        if self.start_min is None:
            return None
        return self.start_min + self.duration_min


@dataclass
class Dataset:
    companies: dict          # id -> Company
    students: dict           # id -> Student
    rooms: dict               # id -> Room
    panels: dict               # id -> Panel
    interviews: dict          # id -> Interview (the demand to be scheduled)
