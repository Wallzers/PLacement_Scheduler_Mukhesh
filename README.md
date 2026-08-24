# 🎓 Placement Week Scheduler (PWS) — Live Defense & Optimization Engine

> **A high-throughput, conflict-aware placement scheduling and real-time disruption management system designed for tier-1 engineering campuses.**

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Defense--Ready-success)]()

---

## 📌 Problem Overview

During college placement week, scheduling collapses daily under real-world operational constraints[cite: 3]:
* **800 Candidates** shortlisted across multiple overlapping dream & mass recruiters[cite: 3].
* **35 Companies** with varying priority tiers, cutoffs, panels, and slot durations[cite: 3].
* **20 Shared Interview Rooms** acting as the hard physical throughput bottleneck[cite: 3, 19].
* **Unpredictable Disasters**: 3-hour recruiter delays, dropped interview panels, mid-day offer acceptances/withdrawals, and room facility breakdowns[cite: 3].

This system replaces the traditional whiteboard with a **Priority-Ordered Slack Scheduler** and a **Minimum-Disturbance Local Repair Re-planner**[cite: 19, 20, 21].

---

## 🚀 Key Features

* **Realistic Power-Law Dataset Engine (`generator.py`)**[cite: 17, 19]
  * **Pareto Shortlisting**: Top 10% high-CGPA candidates appear on 8–12 company shortlists simultaneously[cite: 17, 19].
  * **Branch Affinity**: Hardware roles bias toward ECE/EEE; software roles bias toward CSE/ISE[cite: 17, 19].
  * **Recruiter Tiers**: Day 1 Mass Recruiters $\leftrightarrow$ Core Engineering $\leftrightarrow$ Late-week Startups[cite: 17, 19].

* **Transparent Heuristic Solver (`scheduler.py`)**
  * **Slack-First Ordering**: Prioritizes recruiters with tight $\frac{\text{panel-minutes available}}{\text{minutes demanded}}$ ratios to minimize deadlocks.
  * **Contention Ordering**: Schedules heavily-shortlisted candidates first to clear cross-company graph conflicts early[cite: 19, 21].
  * **100% Explainability**: Every assignment or drop logs an explicit, human-readable reason[cite: 19, 21].

* **State-Preserving Re-planner (`replanner.py`)**
  * **Minimal Churn (`churn_ratio ≈ 1.0`)**: Confines adjustments strictly to the directly invalidated blast radius without reshuffling unrelated students.
  * **Opportunistic Backfill**: When a placed candidate withdraws, their freed room/panel is immediately offered to the highest-CGPA waitlisted candidate[cite: 19, 20].

* **Interactive Day 1 Live Control Room (`dashboard.html`)**
  * Real-time floor occupancy, bottleneck tracker, and Day-by-Day performance scorecard[cite: 15].
  * One-click sandbox injection for live defense scenarios[cite: 15].
  * Line-by-line audit diff feed (*Candidate $\rightarrow$ Recruiter $\rightarrow$ Old Slot $\rightarrow$ New Slot $\rightarrow$ Reason*)[cite: 15].

---

## 📊 System Performance & Benchmark Metrics

| Metric | Measured Value | Operational Meaning |
| :--- | :--- | :--- |
| **Room Utilization** | **91.9%** | Physical rooms are packed near theoretical saturation[cite: 19]. |
| **Interviews Scheduled** | **58.0% (~1,481 / 2,552)**[cite: 19] | Realistic placement rate given the 68% room-bound physical ceiling[cite: 19]. |
| **Average Candidate Wait** | **38.4 min** | Idle gap between back-to-back interviews for multi-shortlisted students[cite: 19, 21]. |
| **Re-plan Churn Ratio** | **1.00**[cite: 19, 20] | $\frac{\text{Interviews Touched}}{\text{Directly Invalidated}}$ — zero disturbance to innocent students[cite: 19, 20]. |

---

## 🏗️ Architecture & Module Breakdown

| Module | Description |
| :--- | :--- |
| **`models.py`**[cite: 18] | Data schemas for Students, Companies, Panels, Rooms, and Interviews[cite: 18]. |
| **`generator.py`**[cite: 17] | Synthetic power-law dataset generator with branch affinities and tiered cutoffs[cite: 17, 19]. |
| **`scheduler.py`**[cite: 21] | Heuristic interval solver prioritizing tight slack ratios and candidate contention[cite: 19, 21]. |
| **`replanner.py`**[cite: 20] | Churn-minimizing local repair engine with opportunistic waitlist backfill[cite: 19, 20]. |
| **`main.py`**[cite: 16] | CLI entry point running the full live defense simulation pipeline[cite: 16, 19]. |
| **`export_dashboard.py`** | Builds the standalone, zero-lag HTML console from JSON outputs. |
| **`dashboard.html`**[cite: 15] | Interactive coordinator control room with live disruption injection and diff feeds[cite: 15]. |

## ⚡ Quickstart Guide

### 1. Prerequisites
Zero external heavy dependencies required. Built purely on standard Python 3.9+ (`random`, `json`, `dataclasses`, `enum`, `bisect`)[cite: 16, 17, 18, 20, 21].

### 2. Run the Scheduler & Disruption Pipeline
```bash
# 1. Generate baseline schedule and execute defense simulation
python3 main.py

# 2. Build the optimized Live Defense Console
python3 export_dashboard.py
