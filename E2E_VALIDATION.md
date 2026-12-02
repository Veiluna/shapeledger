# Final CLI end-to-end evidence

Python 3.14.7

100 seeded random synthetic shard combinations matched direct full-data aggregation exactly.

- Profile export: exit 0, label and counts saved without sample values.
- Baseline/sample comparison: exit 1 when selected `type_added` gate fires. Before=2, after=3; types and presence changes reported.
- CLI shard merge: exit 0, combined samples=5, field denominator=5, missing=3, presence=0.4.
- Duplicate shard and mismatched-label merge requests: exit 2.
- Capped compare/profile CLI: exit 0, each side samples=1 and truncated=true.
- Unselected drift gate and one-sided stdin: exit 0; two-sided stdin and malformed line 2: exit 2 without payload echo.
