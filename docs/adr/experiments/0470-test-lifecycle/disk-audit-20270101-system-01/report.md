# Read-only system/user disk audit

APFS container free at initial native sample: 33,715,568,640 bytes. Data/TM snapshots:0; one nonpurgeable OS update snapshot is preserved.
Deleted-open visible regular files: 99 unique inodes, 396,604,270 logical bytes; no process was stopped for reclaim.

The largest outside-project consumers include macOS wallpaper assets, personal files, VM disks and other applications. They are preserved. No outside-project deletion candidate is admitted by this audit.

| Rank | Directory | Reported allocated GB | Apparent GB |
|---:|---|---:|---:|
| 1 | /Users/agrudin/Library/Application Support/com.apple.wallpaper | 47.340 | 47.340 |
| 2 | /Users/agrudin/Yandex.Disk.localized | 39.553 | 39.552 |
| 3 | /Users/agrudin/Downloads | 26.418 | 26.607 |
| 4 | /Users/agrudin/Pictures | 22.930 | 22.649 |
| 5 | /Applications/Diablo III | 18.596 | 18.603 |
| 6 | /Users/agrudin/dev/csv-workbench/build | 18.275 | 18.310 |
| 7 | /Users/agrudin/.colima/_lima/_disks/colima-pg17-three-servers | 18.073 | 51.540 |
| 8 | /Users/agrudin/.cache/uv/archive-v0 | 17.749 | 16.529 |
| 9 | /Users/agrudin/Library/Containers/com.docker.docker | 17.000 | 64.216 |
| 10 | /Library/Application Support/Steinberg | 16.463 | 16.526 |
| 11 | /Users/agrudin/Documents | 14.763 | 14.599 |
| 12 | /Users/agrudin/.colima/_lima/_disks/colima | 13.788 | 21.475 |
| 13 | /Users/agrudin/.colima/_lima/_disks/colima-pg17-hard-cpu | 8.697 | 27.917 |
| 14 | /Users/agrudin/.colima/_lima/_disks/colima-pg17-stored-ndjson | 8.633 | 25.770 |
| 15 | /Users/agrudin/Library/Application Support/Google | 6.510 | 6.532 |
| 16 | /Applications/DaVinci Resolve | 6.322 | 6.313 |
| 17 | /Users/agrudin/dev/d-core/dcore-api | 5.621 | 5.512 |
| 18 | /Library/Application Support/Adobe | 5.322 | 5.282 |
| 19 | /Users/agrudin/.colima/_lima/_disks/colima-mcp-trino-compare | 5.319 | 17.180 |
| 20 | /Users/agrudin/Library/Application Support/Notion | 5.073 | 4.981 |
| 21 | /Applications/PyCharm.app | 4.318 | 4.288 |
| 22 | /Applications/Xcode.app | 4.288 | 10.490 |
| 23 | /opt/homebrew/Caskroom/miniforge/base/pkgs | 4.113 | 3.901 |
| 24 | /private/tmp/apa-resume-20261230-1644 | 3.869 | 3.604 |
| 25 | /Users/agrudin/.codex/sessions | 3.763 | 3.711 |
| 26 | /private/var/folders/kh/0kc0tcyj5z5_lg7s2qdzc3rm0000gn/T | 3.552 | 3.491 |
| 27 | /Users/agrudin/Music | 3.530 | 3.530 |
| 28 | /Users/agrudin/Library/Application Support/JetBrains | 3.324 | 3.323 |
| 29 | /Users/agrudin/.codex/archived_sessions | 3.244 | 3.242 |
| 30 | /Users/agrudin/Library/Caches/colima | 3.099 | 8.346 |

Paths are nonoverlapping. APFS shared extents, compression, sparse files, hardlinks, rounding and partial permissions prevent treating these figures as promised reclaim.

The raw cancelled System query and original quadratic rank attempt are preserved and excluded. Only the audit's own two auxiliary queries were cancelled; qualification/scientific processes and settings were untouched.

No personal file content or archive payload was opened; no deletion, move, clone, snapshot purge or install was performed.
