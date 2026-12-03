> Historical v1.11 reference evidence; see VALIDATION.md and GROWTH_CHECKS.json for this candidate.

# Inherited review fixes

The following fixes were inherited from 1.10.0 and covered by the current cumulative suite. The new 1.11.0 diff still requires independent review.

# Adopted independent-review fixes

New regression tests were added before these fixes. On the old final implementation, all original 20 tests passed and all 9 new review regression groups failed.

- All versions: flush report/help/version output before success; closed stdout returns 2 without a shutdown traceback.
- v0.2+: remove the UTF-8 BOM only at the start of the first physical line, skip blank records, and preserve line numbers on decoding errors.
- v1.1+: Markdown displays controls, including bidirectional controls, line/paragraph separators, lone surrogates and output-unencodable characters, using visible escapes.
- v1.2+: stdin and file samples share strict UTF-8/BOM handling independent of process encoding.
- v1.5+: exact counter deltas respect decimal thresholds, including equal boundaries and extreme negative exponents.
- v1.7+: exclusive atomic baseline publication preserves every existing output, source alias, hard link and symlink.
- v1.8+: scan path tilde escapes token by token, accepting ~01 but rejecting ~~01; baseline stdin explicitly rejected and documented.
- v1.9+: merge output obeys the same no-overwrite atomic-save rule.
- v1.10: cap is applied to raw JSONL records before UTF-8 decoding; validate truncation/count consistency and reject per-shard caps on multishard aggregates; protocol 2 writes with backward protocol 1 reads.

The hardlink preservation regression skips only if the OS sandbox denies hardlink creation; ordinary files and lexical aliases remain exercised. No production data is used.
