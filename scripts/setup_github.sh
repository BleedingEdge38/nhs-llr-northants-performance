#!/usr/bin/env bash
# Creates labels, milestones and one issue per build step using the GitHub CLI.
# Usage (from repo root, after `gh auth login`):  bash scripts/setup_github.sh
set -euo pipefail
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)

label() { gh label create "$1" --color "$2" --description "$3" --force; }
label data        1f77b4 "Extraction, transform, load, checks"
label analysis    9467bd "SPC, forecasting, benchmarking"
label frontend    ff7f0e "Power BI dashboard"
label docs        7f7f7f "README, report, documentation"
label improvement 2ca02c "Improvement found at a gate review"

ms() { gh api "repos/$REPO/milestones" -f title="$1" -f due_on="$2T23:59:00Z" -f description="$3" >/dev/null || true; }
ms "Phase 0 - Setup"                       2026-12-01 "Tools, repo, CI, project board"
ms "Phase 1 - Reference data & extraction" 2026-12-06 "Config files, A&E and RTT extracts"
ms "Phase 2 - Transform, model & checks"   2026-12-13 "Long table, DuckDB, checks. Gate 1: England reconciles"
ms "Phase 3 - Analytics"                   2026-12-20 "SPC, gap to target, benchmarking. Gate 2"
ms "Phase 4 - Dashboard"                   2027-01-03 "Power BI build. Gate 3: 10-second test"
ms "Phase 5 - Report, forecast & automation" 2027-01-10 "Board report, forecast, monthly refresh"
ms "Phase 6 - Docs & launch"               2027-01-17 "README, demo video, applications"

issue() { gh issue create --title "$1" --label "$2" --milestone "$3" --body "${4:-See Phase-by-Phase Build Guide.}" >/dev/null; echo "created: $1"; }
P0="Phase 0 - Setup"; P1="Phase 1 - Reference data & extraction"; P2="Phase 2 - Transform, model & checks"
P3="Phase 3 - Analytics"; P4="Phase 4 - Dashboard"; P5="Phase 5 - Report, forecast & automation"; P6="Phase 6 - Docs & launch"

issue "Install tools (Python, Git, VS Code, Quarto, R, Power BI Desktop)" docs "$P0"
issue "Code quality: ruff + pre-commit + type hints" data "$P0"
issue "CI workflow on every PR + README badge" data "$P0"
issue "Start DECISIONS.md and data_sources.md" docs "$P0"

issue "organisations.csv verified in ODS" data "$P1"
issue "metrics.yaml checked against planning framework" data "$P1"
issue "events.csv with sourced events" data "$P1"
issue "Download helper with log and checksums (common.py)" data "$P1"
issue "A&E + ECDS 12-hour extract" data "$P1"
issue "RTT full-extract extract + chunked reader" data "$P1"
issue "Inspect raw columns and document definitions" docs "$P1"

issue "Diagnostics (DM01) extract" data "$P2"
issue "Cancer waiting times extract" data "$P2"
issue "transform.py: one long table" data "$P2"
issue "load.py: DuckDB star schema with integer keys + dim_event" data "$P2"
issue "SQL views: v_latest, v_cluster, v_benchmark" data "$P2"
issue "checks.py + tests + dq_report.csv" data "$P2"
issue "Gate 1: reconcile England within 0.1 points" data "$P2"
issue "Publish Parquet + Excel export" data "$P2"

issue "spc.py: XmR limits and Making Data Count rules" analysis "$P3"
issue "Variation/assurance labels as MDC icon codes" analysis "$P3"
issue "Link events to special-cause signals" analysis "$P3"
issue "SPC tests + validate against plotthedots" analysis "$P3"
issue "Gap-to-target and required vs achieved rate" analysis "$P3"
issue "Benchmarking ranks and distance from median" analysis "$P3"
issue "Gate 2 review" analysis "$P3"

issue "Sketch executive page" frontend "$P4"
issue "Theme, Parquet import, star schema with performance rules" frontend "$P4"
issue "Core DAX measures + measures.md" frontend "$P4"
issue "MDC icons in KPI grid with legend" frontend "$P4"
issue "Field-parameter SPC visual with event annotations" frontend "$P4"
issue "What-would-it-take slider" frontend "$P4"
issue "Dynamic narrative headline measure" frontend "$P4"
issue "Executive page + Gate 3 ten-second test" frontend "$P4"
issue "Pages 2-6" frontend "$P4"
issue "Accessibility, mobile layout, Performance Analyzer" frontend "$P4"
issue "Exports: PDF, screenshots, GIF" frontend "$P4"

issue "Holt-Winters indicative forecast" analysis "$P5"
issue "Board report (Quarto, 2 pages)" docs "$P5"
issue "Monthly refresh workflow (GitHub Actions)" data "$P5"

issue "README with findings and What makes this different" docs "$P6"
issue "2-minute demo video" docs "$P6"
issue "Clean-machine test + final checklist" docs "$P6"
issue "LinkedIn post, CV and supporting statement" docs "$P6"
echo "Done. Now add the issues to your Project board (see guide)."
