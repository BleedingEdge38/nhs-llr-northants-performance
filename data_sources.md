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

Every raw file is also logged automatically in `data/raw/download_log.csv` (URL, time, size, SHA-256).
