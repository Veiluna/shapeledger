> Historical v1.11 reference evidence; see VALIDATION.md and GROWTH_CHECKS.json for this candidate.

# Protocol evidence

The following cross-release CLI evidence was inherited from the frozen 1.10.0 snapshot; it is historical, not a new 1.11.0 cross-release run. The current cumulative saved-baseline test additionally checks protocol 1 input with unknown truncation against protocol 2 merged input.

# Actual cross-release CLI protocol validation

- v1.7 exported protocol 1; v1.10 read and compared it successfully (exit 0).
- v1.10 exported protocol 2; v1.8 and v1.9 rejected it safely (exit 2).
- Only synthetic samples were used.
