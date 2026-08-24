"""
Dataset generator for the Placement Week Scheduler.

The whole point of this file is that the *shape* of the data is what creates
real scheduling conflicts. Naive uniform-random generation produces an easy,
unrealistic instance. Real placement season has structure:

  1. Company tiers are not symmetric.
     - A handful of MASS_RECRUITERS (~4-5 of 35) shortlist hundreds of students,
       run many panels in parallel, sit on Day 1, and have low-ish CGPA cutoffs
       (they're optimizing for volume hires).
     - CORE companies (~mid 60%) shortlist tens to ~150 students, 2-4 panels,
       spread across all 4 days, mid cutoffs.
     - NICHE companies (small set) have high CGPA cutoffs, tiny shortlists
       (10-40), 1 panel, and tend to land late in the week (Day 3-4) because
       they're picky and slower to finalize headcount.

  2. Student CGPA is NOT uniform — it's roughly normal, and a company's
     shortlist is drawn preferentially from students who clear ITS cutoff,
     weighted toward higher CGPA (companies rank and shortlist top-down within
     the eligible pool, they don't shortlist uniformly at random from everyone
     eligible).

  3. Top students appear on many overlapping shortlists. This is the single
     biggest source of real scheduling conflict: a 9.2 CGPA CSE student clears
     nearly every cutoff, gets shortlisted by 8-12 companies, and several of
     those companies are mass recruiters that all want Day-1 slots. This is
     modeled directly, not left to chance -- shortlist probability for a
     student scales with (cgpa - cutoff) and with company tier appeal.

  4. Branch matters for some companies (e.g. hardware/core companies skew
     ECE/EEE, software-heavy companies skew CSE/ISE) which further clusters
     demand rather than spreading it evenly.
"""

import random
from models import (
    Company, Student, Room, Panel, Interview, Dataset, Tier,
    DAY_LENGTH_MIN, NUM_DAYS,
)

BRANCHES = ["CSE", "ISE", "ECE", "EEE", "MECH", "CIVIL"]
SOFTWARE_LEANING = {"CSE", "ISE"}
HARDWARE_LEANING = {"ECE", "EEE"}

MASS_RECRUITER_NAMES = [
    "TCS", "Infosys", "Wipro", "Accenture", "Cognizant",
]
CORE_NAMES = [
    "Bosch", "Continental", "Qualcomm", "Texas Instruments", "Nvidia",
    "Sarvam AI", "Uniphore", "Netradyne", "Zoho", "Freshworks",
    "Flipkart", "Swiggy", "Rapido", "Razorpay", "PhonePe",
    "Siemens", "Honeywell", "ABB", "Schneider Electric", "L&T",
    "Tata Elxsi", "HCL", "Capgemini", "Deloitte", "EY",
]
NICHE_NAMES = [
    "Ati Motors", "CynLr", "Minus Zero", "Myelin Foundry",
    "Uncanny Vision", "SandLogic", "Emergent", "Enterpret",
]


def _clip(x, lo, hi):
    return max(lo, min(hi, x))


def generate_students(n: int, rng: random.Random) -> dict:
    students = {}
    for i in range(n):
        branch = rng.choice(BRANCHES)
        # Roughly normal CGPA distribution, mean 7.2, sd 1.0, clipped to [5.0, 9.8]
        cgpa = round(_clip(rng.normalvariate(7.2, 1.0), 5.0, 9.8), 2)
        sid = f"S{i+1:04d}"
        students[sid] = Student(
            id=sid,
            name=f"Student_{i+1}",
            branch=branch,
            cgpa=cgpa,
        )
    return students


def generate_companies(n: int, rng: random.Random) -> dict:
    companies = {}
    # Fixed small mass-recruiter set, rest split core/niche
    n_mass = min(5, n)
    n_niche = max(3, n // 6)
    n_core = n - n_mass - n_niche

    def make(name, tier, idx):
        cid = f"C{idx:03d}"
        if tier == Tier.MASS_RECRUITER:
            # Bulk-hire screening rounds: many panels, short slots -- panels
            # are NOT meant to be the bottleneck here, shared rooms are (that's
            # the resource named in the brief). Spread across Day 1-2, not all
            # piled on Day 1, or the instance becomes structurally broken
            # rather than "usually infeasible."
            cutoff = round(rng.uniform(5.5, 6.5), 1)
            duration = rng.choice([10, 12, 15])
            panels = rng.randint(8, 14)
            day = rng.choices([0, 1], weights=[3, 2])[0]
            shortlist_target = rng.randint(120, 220)
        elif tier == Tier.CORE:
            cutoff = round(rng.uniform(6.0, 7.5), 1)
            duration = rng.choice([20, 25, 30])
            panels = rng.randint(3, 5)
            day = rng.choices([0, 1, 2, 3], weights=[2, 3, 2, 2])[0]
            shortlist_target = rng.randint(30, 110)
        else:  # NICHE
            cutoff = round(rng.uniform(7.5, 8.8), 1)
            duration = rng.choice([30, 40, 45])
            panels = 1
            day = rng.choices([0, 1, 2, 3], weights=[1, 1, 3, 4])[0]
            shortlist_target = rng.randint(10, 40)

        companies[cid] = Company(
            id=cid, name=name, tier=tier, cgpa_cutoff=cutoff,
            interview_duration_min=duration, num_panels=panels,
            day_index=day, shortlist_size=shortlist_target,
        )

    idx = 1
    for i in range(n_mass):
        make(MASS_RECRUITER_NAMES[i % len(MASS_RECRUITER_NAMES)], Tier.MASS_RECRUITER, idx)
        idx += 1
    for i in range(n_core):
        make(CORE_NAMES[i % len(CORE_NAMES)], Tier.CORE, idx)
        idx += 1
    for i in range(n_niche):
        make(NICHE_NAMES[i % len(NICHE_NAMES)], Tier.NICHE, idx)
        idx += 1

    return companies


def assign_shortlists(companies: dict, students: dict, rng: random.Random):
    """
    For each company, build a shortlist biased toward high-CGPA students who
    clear its cutoff, with a branch-affinity nudge for hardware/software-leaning
    companies. This is what creates realistic overlapping-shortlist conflicts.
    """
    student_list = list(students.values())

    hardware_companies = {"Bosch", "Continental", "Qualcomm", "Texas Instruments",
                           "Siemens", "Honeywell", "ABB", "Schneider Electric", "L&T",
                           "Ati Motors", "CynLr"}

    for company in companies.values():
        eligible = [s for s in student_list if s.cgpa >= company.cgpa_cutoff]
        if not eligible:
            continue

        def weight(s):
            w = (s.cgpa - company.cgpa_cutoff) + 0.5  # higher CGPA above cutoff -> more likely
            if company.name in hardware_companies:
                w *= 2.2 if s.branch in HARDWARE_LEANING else 0.6
            else:
                w *= 2.0 if s.branch in SOFTWARE_LEANING else 0.8
            return max(w, 0.05)

        weights = [weight(s) for s in eligible]
        k = min(company.shortlist_size, len(eligible))
        # weighted sample without replacement
        chosen = set()
        pool = list(zip(eligible, weights))
        while len(chosen) < k and pool:
            total = sum(w for _, w in pool)
            r = rng.uniform(0, total)
            upto = 0
            for i, (s, w) in enumerate(pool):
                upto += w
                if upto >= r:
                    chosen.add(s.id)
                    pool.pop(i)
                    break
        for sid in chosen:
            students[sid].shortlisted_by.append(company.id)
        company.shortlist_size = len(chosen)  # true realized size


def generate_rooms(n: int) -> dict:
    return {f"R{i+1:02d}": Room(id=f"R{i+1:02d}") for i in range(n)}


def generate_panels(companies: dict) -> dict:
    panels = {}
    for c in companies.values():
        for p in range(c.num_panels):
            pid = f"{c.id}-P{p+1}"
            panels[pid] = Panel(id=pid, company_id=c.id)
    return panels


def generate_interviews(companies: dict, students: dict) -> dict:
    interviews = {}
    counter = 1
    for s in students.values():
        for cid in s.shortlisted_by:
            company = companies[cid]
            iid = f"I{counter:05d}"
            interviews[iid] = Interview(
                id=iid, student_id=s.id, company_id=cid,
                duration_min=company.interview_duration_min,
            )
            counter += 1
    return interviews


def generate_dataset(
    num_students=800, num_companies=35, num_rooms=20, seed=42
) -> Dataset:
    rng = random.Random(seed)
    students = generate_students(num_students, rng)
    companies = generate_companies(num_companies, rng)
    assign_shortlists(companies, students, rng)
    rooms = generate_rooms(num_rooms)
    panels = generate_panels(companies)
    interviews = generate_interviews(companies, students)

    return Dataset(
        companies=companies, students=students, rooms=rooms,
        panels=panels, interviews=interviews,
    )


if __name__ == "__main__":
    ds = generate_dataset()
    print(f"Companies: {len(ds.companies)}")
    print(f"Students: {len(ds.students)}")
    print(f"Rooms: {len(ds.rooms)}")
    print(f"Panels: {len(ds.panels)}")
    print(f"Interviews (demand): {len(ds.interviews)}")
    tier_counts = {}
    for c in ds.companies.values():
        tier_counts[c.tier.value] = tier_counts.get(c.tier.value, 0) + 1
    print("Tier breakdown:", tier_counts)
    max_shortlisted = max(ds.students.values(), key=lambda s: len(s.shortlisted_by))
    print(f"Most-shortlisted student: {max_shortlisted.id} "
          f"(CGPA {max_shortlisted.cgpa}) on {len(max_shortlisted.shortlisted_by)} lists")
    zero_shortlist = sum(1 for s in ds.students.values() if not s.shortlisted_by)
    print(f"Students with zero shortlists: {zero_shortlist}")
