# shapeledger 1.30.0

[Download single-file CLI](https://github.com/Veiluna/shapeledger/releases/download/v1.30.0/shapeledger.py) · [中文说明](README.zh-CN.md)

**Value-free CI handoff summary**. Download only `shapeledger.py` into an empty directory and run the self-contained synthetic demo (Python 3.11+, no dependencies or network):

```sh
python shapeledger.py inspect --demo --view handoff
```

The same real validation and inspection pipeline produces JSON from **3 samples and 8 observed paths**. The demo `optional` field has 2 observations / 3 parent objects, with explicit null separate from its one missing observation. `only_null` supplies a positive null-only case; `items` includes empty arrays and mixed element types. [Actual command output](DEMO_OUTPUT.json).

## Reproducible baseline and CI workflow

```sh
python shapeledger.py profile examples/before.json --label api --save api-baseline.json
python shapeledger.py inspect api-baseline.json --expect-label api --view handoff
python shapeledger.py compare api-baseline.json examples/after.json --baseline --expect-label api --fail-on type_removed
```

`profile --save` requires a new destination; inspection never creates files. Redirect stdout explicitly to save CI artifacts or hand aggregate JSON to an agent for contract review. Baselines are fully validated before use; schema, label, shard IDs and truncation metadata retain source identity. Missing legacy metadata remains `null` (unknown). Names and labels may still be sensitive even without payload values.

## Available inspection views

- `paths` — Observed path inventory
- `types` — Known type distributions
- `missing` — Missing-field ranking
- `nulls` — Explicit-null ranking
- `multitype` — Multiple-type paths
- `empty-arrays` — Empty-array observations
- `deepest` — Deepest observed paths
- `opportunities` — Parent-object opportunities
- `low-sample` — Low-observation paths
- `children` — Object child-field inventory
- `elements` — Array element type inventory
- `null-only` — Null-only observed paths
- `complete` — Fully observed object fields
- `optional` — Optional observed object fields
- `sparsity` — Field sparsity intervals
- `depths` — Paths grouped by depth
- `exact` — Exact path inspection
- `coverage` — Coverage overview and CI gate
- `handoff` — Value-free CI handoff summary

Only observed paths are listed. Missing fields use observed parent-object opportunities; roots and array elements have no object-field denominator. Explicit null is present and distinct from missing. Unknown metadata and inapplicable denominators stay `null`. Empty lists mean no qualifying observed evidence, not proof of absence in production.

Empty-array counts use observed arrays as denominator; an array with zero observed elements has unknown element types.

`--min-observations 3` controls the low-sample cutoff (strictly fewer than the threshold).

Sparsity intervals group observed object fields by missing / parent objects: dense [0, 0.1), partial [0.1, 0.5), sparse [0.5, 1]; paths without field denominators are counted as unknown.

Depth counts typed path tokens below `$`, including array element tokens.

Exact lookup requires `--path` and matches the complete typed path literally; an unobserved path returns an empty list.

`inspect --demo --view coverage --min-complete-fraction 0.8` gates complete observed fields / observed fields with parent-object denominators. Exit 1 means below threshold or unknown; exit 0 means the sample coverage gate passed. Ratios compare exactly. Other views reject the coverage gate. This does not certify production coverage.

The handoff view bundles sample/path counts, observed type names and original truncation metadata for CI or agent review without payload values.

## Complete comparison and baseline guide

All existing commands remain: `compare`, `profile`, `merge`, per-side saved-baseline comparison, JSON/JSONL/stdin parsing, path includes/excludes, presence thresholds, selected drift exit gates and sample caps. See [the full established command guide](COMPARISON_REFERENCE.md) for exact formats, contracts, examples, failure behavior and compatibility. Original historical headings are retained.

Exit 0: success; exit 1: selected compare/coverage gate failed; exit 2: invalid input, usage or output failure. The CLI never prints payload values or parser fragments. [MIT](LICENSE) · [Validation](VALIDATION.md).
