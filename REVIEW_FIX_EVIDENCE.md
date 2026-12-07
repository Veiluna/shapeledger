# First review repairs: v3.5.0

Private revised candidate; a new independent diff review is still required.

Type-list order is normalized as set semantics when comparing contract definitions. Saved audits reject inconsistent sample caps, exact raw boolean/integer types, root/field denominators, object opportunities and element multiplicity; per-path evidence must agree. Genuine definition changes remain rule_changed.

Before SHA256: `7c46889caf269fbf0538080b473b5d78807d96bb610fd03faecc77ddc995b2d1`.

After SHA256: `da5efa9b55c00809d2126a74947551e5e915ba63b40079c88794aa2aaa153118`.

[Red/green incremental proof](REVIEW_FIX_DELTA.json) · [Full cumulative tests](MAJOR_CHECKS.json)

- [REVIEW_FIX_PY311.json](REVIEW_FIX_PY311.json)
- [REVIEW_FIX_PY314.json](REVIEW_FIX_PY314.json)
- [MAJOR_E2E_PY311.json](MAJOR_E2E_PY311.json)
- [MAJOR_E2E_PY314.json](MAJOR_E2E_PY314.json)
