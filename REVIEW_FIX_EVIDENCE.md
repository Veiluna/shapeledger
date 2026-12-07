# First review repairs: v3.6.0

Private revised candidate; a new independent diff review is still required.

Type-list order is normalized as set semantics when comparing contract definitions. Saved audits reject inconsistent sample caps, exact raw boolean/integer types, root/field denominators, object opportunities and element multiplicity; per-path evidence must agree. Genuine definition changes remain rule_changed.

Before SHA256: `bdbcce04705e80bae59eef384104052ff8ed2aedc523e9a32e5462bbd061e418`.

After SHA256: `c7f2682e1f36ed8dcc9161aa66a95bcd5cfe48d93260f582113e1d9bf022a2dd`.

[Red/green incremental proof](REVIEW_FIX_DELTA.json) · [Full cumulative tests](MAJOR_CHECKS.json)

- [REVIEW_FIX_PY311.json](REVIEW_FIX_PY311.json)
- [REVIEW_FIX_PY314.json](REVIEW_FIX_PY314.json)
- [MAJOR_E2E_PY311.json](MAJOR_E2E_PY311.json)
- [MAJOR_E2E_PY314.json](MAJOR_E2E_PY314.json)
