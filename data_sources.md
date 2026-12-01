# Data sources

All data is published, aggregated NHS England statistics. No patient-level data is used.

| Dataset | Publisher page (URL) | Files / format | Downloaded | Columns used | Definition notes |
| --- | --- | --- | --- | --- | --- |
| A&E attendances and emergency admissions | | Monthly CSV, provider | | | |
| A&E supplementary ECDS analysis (12 hours) | | Monthly Excel, provider | | | |
| Consultant-led RTT waiting times | | Monthly full CSV extract (zip) | | | |
| Diagnostic waiting times and activity (DM01) | | Monthly Excel | | | |
| Cancer waiting times | | Monthly Excel/CSV | | | |
| NHS ODS (etr.csv) | | CSV | | | |
| NHS England Medium Term Planning Framework 2026/27 to 2028/29 | https://www.england.nhs.uk/long-read/medium-term-planning-framework-delivering-change-together-2026-27-to-2028-29/ | 2026-12-01 (checked online, not downloaded) | Success measures tables in s3.1 (RTT 18 weeks, DM01, cancer FDS, 62-day) and s3.2 (A&E 4-hour, 12-hour) | National planning guidance published 24 Oct 2025, setting 2026/27 and 2028/29 targets. Source of every target and note in config/metrics.yaml. |
| NHS England, Preparedness for potential industrial action in the NHS | https://www.england.nhs.uk/publication/preparedness-for-potential-industrial-action-in-the-nhs/ | 2026-12-01 (checked online) | Strike start and end dates, Jan 2024 to Apr 2026 | NHS England's index of letters and data reports for each round of industrial action. Source for events.csv strike rows. Does not cover 2023, which is in the archive. |
| NHS England, industrial action news posts and letters (Oct 2023 to Jul 2025) | See source_url column in config/events.csv | 2026-12-01 (checked online) | Strike start and end dates | Individual NHS England pages confirming each strike's dates, used where the index page doesn't cover the period or a direct letter exists. |
| NHS England, Changes to cancer waiting times standards from 1 October 2023 | https://www.england.nhs.uk/long-read/changes-to-cancer-waiting-times-standards-from-1-october-2023/ | 2026-12-01 (checked online) | Effective date of the change | Letter confirming the move from 10 cancer standards to 3 (28-day FDS, 31-day, 62-day) from 1 Oct 2023. Source for the cancer standards row in events.csv. |

Every raw file is also logged automatically in `data/raw/download_log.csv` (URL, time, size, SHA-256).
