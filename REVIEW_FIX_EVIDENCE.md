# First review repairs: v3.4.0

Private revised candidate; a new independent diff review is still required.

Type-list order is normalized as set semantics when comparing contract definitions. Saved audits reject inconsistent sample caps, exact raw boolean/integer types, root/field denominators, object opportunities and element multiplicity; per-path evidence must agree. Genuine definition changes remain rule_changed.

Before SHA256: `d612aad0d7e85ec90678a8cfca60b244ee41a4fec136536b14c66eef469535c7`.

After SHA256: `cde2607bae817e13ac9b068f9ab12be32388609a24e4053754a3620bdc048564`.

[Red/green incremental proof](REVIEW_FIX_DELTA.json) · [Full cumulative tests](MAJOR_CHECKS.json)

- [REVIEW_FIX_PY311.json](REVIEW_FIX_PY311.json)
- [REVIEW_FIX_PY314.json](REVIEW_FIX_PY314.json)
- [MAJOR_E2E_PY311.json](MAJOR_E2E_PY311.json)
- [MAJOR_E2E_PY314.json](MAJOR_E2E_PY314.json)
