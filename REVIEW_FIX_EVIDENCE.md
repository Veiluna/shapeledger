# First review repairs: v3.2.0

Private revised candidate; a new independent diff review is still required.

Type-list order is normalized as set semantics when comparing contract definitions. Saved audits reject inconsistent sample caps, exact raw boolean/integer types, root/field denominators, object opportunities and element multiplicity; per-path evidence must agree. Genuine definition changes remain rule_changed.

Before SHA256: `d74cf0f045dbdb7dc24365aa69c1fafb266cca2cbff49cb2114a65da69825f66`.

After SHA256: `140285568ac6402c2241db29c0202be6a7e4180e5610ad677d3cd00077869457`.

[Red/green incremental proof](REVIEW_FIX_DELTA.json) · [Full cumulative tests](MAJOR_CHECKS.json)

- [REVIEW_FIX_PY311.json](REVIEW_FIX_PY311.json)
- [REVIEW_FIX_PY314.json](REVIEW_FIX_PY314.json)
- [MAJOR_E2E_PY311.json](MAJOR_E2E_PY311.json)
- [MAJOR_E2E_PY314.json](MAJOR_E2E_PY314.json)
