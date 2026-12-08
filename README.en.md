# ShapeLedger 3.48.0

[Download ShapeLedger v3.48.0 single file](https://github.com/Veiluna/shapeledger/releases/download/v3.48.0/shapeledger.py) · Python 3.11+ · [Try the latest version online](https://veiluna.github.io/shapeledger/WORKBENCH_DEMO.html)

**Printable field handoff.** Generate a local interactive HTML workbench from your own JSON/JSONL samples. Standard library only; no server, dependencies or network required.

```sh
python shapeledger.py workbench --demo --save WORKBENCH_DEMO.html
```

Open `WORKBENCH_DEMO.html` in a browser. The self-contained demo is synthetic; no files are required.

[Practical guide to the five tools](https://gist.github.com/Veiluna/1f0e3235d7e26d18eb5b4f601e8943e0).

This version adds **Check an independent input against a saved shape allowlist**. See [the current operation](README.md).

## Use real local files

```sh
python shapeledger.py workbench samples.json --label api --save fields.html
```

For the bundled, explicitly synthetic external file:

```sh
python shapeledger.py workbench examples/workbench.json --label api --save WORKBENCH_DEMO.html
```

Each destination must be new. Input parsing and output encoding finish before publication. Existing files are never overwritten. Open the new file locally and use the controls above the observed directory. Path labels remain visible; sample payload values are omitted. Explicit null, missing and unknown denominators stay separate. A JSON document is one sample, including a root array; use JSONL for one JSON sample per line.

## This release

Printable field handoff. See [browser acceptance and validation](VALIDATION.md).

## Cumulative workbench operations

- Value-free field workbench
- Field-path search
- Observed type details
- Observed-type filter
- Multiple-type fields
- Explicit-null ordering
- Decidable missing fields
- Exact typed-path depth
- Exact ancestor subtrees
- Structure breadcrumbs
- Leaf-field view
- Observation ordering
- Inclusive evidence minimum
- Field handoff selection
- Value-free field JSON download
- Editable contract draft
- Two-field evidence comparison
- Top-level field groups
- Source and sampling evidence
- Printable field handoff

## Historical v3.9.0 CLI reference

The section below preserves historical documentation and links to older attachments. Use the current version download above for the workbench.

# ShapeLedger 3.9.0

[Download single-file release](https://github.com/Veiluna/shapeledger/releases/download/v3.9.0/shapeledger.py) · [中文说明](README.zh-CN.md)

**Markdown regression handoff.**

Download only `shapeledger.py` into an empty directory. Python 3.11+, no dependencies, repository, examples or network are needed.

```sh
python shapeledger.py check-diff --demo --output markdown
```

The demo has **1 newly failing rule** and **1 recovered rule** from two independently computed check products.

[Actual self-contained command output](MAJOR_DEMO_OUTPUT.md).

## New workflow

```sh
python shapeledger.py profile examples/before.json --label api --save baseline.json
python shapeledger.py check baseline.json --expect-label api --contract examples/contract.json --save check-before.json
```

Edit [this complete contract](examples/contract.json) for your own policy. Each saved output destination must be new.

```json
{
  "schema": "shapeledger.contract/1",
  "rules": [
    {
      "id": "status-type",
      "kind": "allowed-types",
      "path": "$/k:status",
      "types": [
        "string"
      ]
    }
  ]
}
```

The built-in `check --demo` intentionally returns **exit 1**: `optional` has one explicit null among two observations, while its allowed types contain only `string`. To get a passing type policy, include both `null` and `string`; leave other rule thresholds consistent with your intended policy. This expected failure demonstrates the CI decision.

```sh
python shapeledger.py contract-template baseline.json --expect-label api > contract.json
```

Review and edit generated sample-derived allowed-type rules before adopting them as policy.

Create a second baseline with the same `api` label, check the same edited contract into `check-after.json`, then run:

```sh
python shapeledger.py check-diff check-before.json check-after.json
```

## Behavior and evidence boundaries

Contracts use `shapeledger.contract/1`, distinct named rules, exact typed JSON paths and only the fields declared for each supported rule kind. Each check reports pass/fail/unknown and value-free aggregate counters. An unobserved path is unknown for type rules. Explicit null remains present and separate from missing. `check` exits 0 for all pass, 1 for fail or unknown, and 2 for invalid input; `--save` writes a new reusable check product and refuses overwrite. Required-path rules can decide observed absence only with nonempty, explicitly untruncated evidence. Root/array paths have no object-field missing denominator. Empty arrays provide no element-type evidence. Forbidden paths can pass on observed absence only with nonempty, explicitly untruncated evidence. `check-diff` validates both saved products and their statuses/counters, and requires the same dataset label. Stable rule IDs with changed definitions become rule_changed rather than measurement regressions. New failures are any comparable non-fail → fail transition; fail → pass is recovered. Missing evidence remains unknown. Prior to the new-failure gate, check-diff exits 0 for valid analysis even when failures are listed. Allowed type lists are sets: changing only their order preserves the rule identity and cannot suppress a new failure. Saved evidence also validates exact boolean/integer types, sampling caps and truncation constraints, root/field denominator categories, sample opportunities and array element multiplicity. If the check contains both an array and its direct element path, the child type counts must match the element counts recorded by the parent. An empty array can leave the child unobserved. `--fail-on-new` returns 1 only when comparable rules newly fail; unchanged failures, rule edits and newly added rules do not trigger this gate. `--output markdown` escapes field/rule identifiers and produces a human-readable handoff using the same validated diff.

## Cumulative capabilities

- Versioned structure contracts
- Required observed paths
- Minimum observation evidence
- Missing-field budgets
- Explicit-null budgets
- Parent-opportunity minimums
- Empty-array restrictions
- Array element type contracts
- Forbidden observed paths
- Editable contract templates
- Saved contract-check regression analysis
- Contract rule lifecycle
- Decidable-to-unknown transitions
- Unknown-to-decidable transitions
- Evidence counter deltas
- Path-level regression groups
- Rule-kind regression groups
- Preserved source provenance
- New-failure-only CI gate
- Markdown regression handoff

## Retained 1.x comparison and review guide

The following reference documents established entry points that still run in this candidate. Historical release descriptions below refer to the retained 1.x workflow.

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
