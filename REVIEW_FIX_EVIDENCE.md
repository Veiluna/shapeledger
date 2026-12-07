# First review repairs: v3.3.0

Private revised candidate; a new independent diff review is still required.

Type-list order is normalized as set semantics when comparing contract definitions. Saved audits reject inconsistent sample caps, exact raw boolean/integer types, root/field denominators, object opportunities and element multiplicity; per-path evidence must agree. Genuine definition changes remain rule_changed.

Before SHA256: `60f7b33da22f1bed013a07a6b7d28f0e011440fc63917e6886c4dce5d4fc7479`.

After SHA256: `623ce1bea51c247d82fd7e6b72cbea2fa081e170ba963a70cad3b74a41fc54bc`.

[Red/green incremental proof](REVIEW_FIX_DELTA.json) · [Full cumulative tests](MAJOR_CHECKS.json)

- [REVIEW_FIX_PY311.json](REVIEW_FIX_PY311.json)
- [REVIEW_FIX_PY314.json](REVIEW_FIX_PY314.json)
- [MAJOR_E2E_PY311.json](MAJOR_E2E_PY311.json)
- [MAJOR_E2E_PY314.json](MAJOR_E2E_PY314.json)
