# shapeledger 1.11.0

[Download the single-file CLI](https://github.com/Veiluna/shapeledger/releases/download/v1.11.0/shapeledger.py) · [Before sample](examples/before.json) · [After sample](examples/after.json)

See API shape drift before your agent does. A single local Python file compares JSON samples without printing payload values.

Useful for API fixture checks, model response contracts and event schema reviews. Python 3.11+; no pip install,
network calls, telemetry, credentials, server or runtime dependencies.

```sh
python shapeledger.py --version
python shapeledger.py compare examples/before.json examples/after.json
python -B -m unittest -v
```

Download `shapeledger.py` into your repository and run those same commands from CI or an agent shell.
Only schema field names, escaped paths, type names and aggregate counts appear in reports. Field names may themselves
be sensitive; treat schema reports accordingly. Parser errors omit payload fragments. Duplicate object members,
NaN, Infinity and numeric overflow to infinity are rejected rather than silently altering the observed schema.
A JSON document is **one sample**, including a root array. Booleans and numbers are distinct types.

## Available capabilities

- Root types and sample counts
- JSONL streaming samples and safe line errors
- Nested object paths with collision-safe escaping
- Array element profiles and empty-array observations
- Parent-object field presence and missing counts
- Explicit null counts separate from missing
- Observed type sets per path
- Observed field additions and removals
- Type additions and removals
- Stable sorted JSON reports
- Escaped Markdown difference tables
- One-sided stdin input
- Included path subtrees
- Excluded path subtrees
- Presence-rate change thresholds
- Selected drift kinds as CI exit gates
- Value-free reusable baseline export
- Validated baseline-to-sample comparisons
- Compatible shard merging with recounted denominators
- Per-input sample limits and truncation disclosure

`.jsonl` / `.ndjson` selects JSONL automatically; other names select JSON. `--format jsonl` overrides detection.
Blank JSONL lines are skipped; invalid records, including invalid UTF-8 bytes, report their physical one-based line number. Empty JSONL has zero samples.
JSONL is read one line at a time; each record is decoded in memory. A single JSON document is decoded in memory.

Paths start at `$`. An object key is `/k:` plus its JSON Pointer escaped name (`~` becomes `~0`, `/` becomes `~1`).
An empty key is `/k:`. Reports retain field names; they never retain field values.

Array elements share `/i:*`; a literal object key `i:*` becomes `/k:i:*`, so object and array paths cannot collide.
Empty arrays increment `empty_arrays` without inventing an observed element type.

Field presence is `observations / parent_objects`: only observed **object** instances at the immediate parent count.
Absent parent objects, null parents and scalar parents add no denominator to their children. Array-element paths have
no field presence denominator. A path absent from all samples is unobserved, not a fabricated zero-rate field.

An explicit null is a present field with type `null`; `nulls` and `missing` are separate counts.

Field additions/removals require an observed object parent on both sides. If one side never observes that parent,
there is insufficient evidence for child-field disappearance. Differences describe these samples, not production errors.

```sh
python shapeledger.py compare examples/before.json examples/after.json --output json
```

JSON output uses sorted keys and paths; repeated comparisons produce identical bytes. Reports include both complete
profiles plus `changes`. Numeric type counts aggregate integers and finite floats as `number`.

Use `--output markdown` for an escaped Markdown difference table. Control characters, lone surrogates and characters unavailable in the output encoding use visible Unicode escapes.

Use `-` for exactly one compare input, e.g. `cat examples/after.json | python shapeledger.py compare examples/before.json -`. File and stdin bytes use the same strict UTF-8 decoder and accept an initial UTF-8 BOM, independently of process encoding. stdin auto-detects as JSON; pass `--format jsonl` for JSONL stdin.

Repeat `--include '$/k:status'` to select exact paths and descendant subtrees. Selection filters differences; complete aggregate profiles remain in reports and exports.

Repeat `--exclude '$/k:debug'` to exclude subtrees. Exclusion takes precedence over inclusion; prefixes respect token boundaries.

`--presence-threshold 0.1` reports a presence change only when its absolute fractional delta is **greater than** 0.1. Comparison uses exact counter ratios and the decimal threshold, so 3/5 to 4/5 is exactly 0.2 and does not exceed 0.2. Default 0 reports every nonzero delta; this does not suppress field/type changes.

```sh
python shapeledger.py compare examples/before.json examples/after.json --output json --fail-on type_added --fail-on field_removed
```

Exit **0**: comparison succeeded and no selected gate fired. Exit **1**: at least one selected change kind occurred.
Exit **2**: input, usage or report-writing failure. Without `--fail-on`, drift is informational. Gate choices:
`field_added`, `field_removed`, `type_added`, `type_removed`, `presence_changed`. Filters and presence threshold apply before gates.

```sh
python shapeledger.py profile examples/before.json --label api-v1 --save baseline.json
```

Baselines contain schema `shapeledger.profile/2`, a required dataset label, a random shard identity and aggregate counts.
They contain no sample values, filenames or timestamps. A label is metadata supplied by the caller; it is not authentication.
Baseline UUIDs vary between exports; stable comparison JSON does not include generated IDs.
`--save` requires a new destination. Existing files, including source aliases, hard links and symlinks, are never replaced.
The full UTF-8 baseline is flushed and published atomically in the destination directory (exclusive Windows rename or
POSIX hard link). A concurrent destination creation fails safely. Choose a new filename for subsequent exports.

```sh
python shapeledger.py compare baseline.json examples/after.json --baseline --expect-label api-v1 --output json
```

Baseline import validates schema, expected label, type counts, paths, parent relationships and derived presence counters.
Unknown or malformed baseline fields are rejected; newer incompatible schemas are not guessed.
Baseline input must be a named UTF-8 file: `compare - SAMPLE --baseline` is rejected explicitly. Sample stdin remains supported.

```sh
python shapeledger.py profile examples/after.json --label api-v1 --save second.json
python shapeledger.py merge baseline.json second.json --label api-v1 --save merged.json
```

Merge requires the same label and supported schema, preserves constituent shard identities and rejects repeated or overlapping
identities. It sums observations and recomputes all parent denominators, missing counts and rates across the union of fields.
Callers must ensure independently exported shards represent disjoint samples; different UUIDs cannot prove sample disjointness.
Never merge repeated exports of the same dataset to inflate evidence.

```sh
python shapeledger.py compare examples/before.jsonl examples/after.jsonl --max-samples 1 --output json
python shapeledger.py profile examples/before.jsonl --label api-v1 --save capped.json --max-samples 1
```

`--max-samples N` limits each sample input independently to its first N nonblank records (positive integer).
Each profile discloses `truncated` and `max_samples`. One extra nonblank line establishes truncation without parsing it;
records beyond the cap are not validated. Exact N records with no further nonblank line is not truncated.
This includes undecodable bytes after the cap: they establish truncation without being decoded.
An imported aggregate baseline retains its exported count/cap: it cannot be re-sampled; export with a cap first.
Merged profiles preserve truncation if any constituent was truncated; the merged limit is null because caps were per shard.
Merging one input retains its existing cap. Truncated zero-sample profiles and inconsistent cap/count combinations are rejected.
Version 1.10 writes protocol `shapeledger.profile/2` with truncation metadata and can also read legacy
`shapeledger.profile/1` baselines. Versions 1.8 and 1.9 only read protocol 1 and reject protocol 2 explicitly.

Example CLI result (abridged, from the synthetic fixtures):

```json
{"kind": "type_added", "path": "$/k:status", "type": "number"}
{"kind": "type_removed", "path": "$/k:status", "type": "string"}
```

CI example above exits 1 because `type_added` is selected. Removing the gates exits 0. Malformed input exits 2.

## 中文简明使用

下载 `shapeledger.py`，使用 Python 3.11+ 执行 `python shapeledger.py compare 旧样本.json 新样本.json`。
输入仅在本机读取，报告保留字段名和结构统计，不输出字段原值。差异只是样本证据，不能直接认定生产故障。
运行 `python -B -m unittest -v` 可验证随附的合成测试；每个版本只开放本版及此前的功能。

## Saved baseline against saved baseline (1.11.0)

```sh
python shapeledger.py profile examples/before.json --label api --save before-baseline.json
python shapeledger.py profile examples/after.json --label api --save after-baseline.json
python shapeledger.py compare before-baseline.json after-baseline.json --against-baseline --expect-label api --output json
python shapeledger.py compare before-baseline.json after-baseline.json --against-baseline --expect-label api --fail-on type_removed
```

`--against-baseline` reads **both positional inputs as saved baselines**. It validates each complete object, schema, counters and shard metadata using the existing baseline validator. Both must match the single required `--expect-label`; the label identifies the same dataset on both sides, rather than separate before/after versions. `--baseline` is redundant but accepted alongside it. The earlier `--baseline` mode alone still compares a saved before baseline to after samples.

Only JSON reports from `--against-baseline` identify each input under `sources`, retaining each baseline's original schema, label and shard IDs. Existing sample and single `--baseline` comparisons omit `sources`; equivalent independently exported baselines keep byte-identical single-baseline JSON output despite different shard IDs. The corresponding `before` and `after` profiles retain their own counts, truncation and cap metadata. Old profile/1 baselines without truncation metadata stay unknown (the JSON profile omits it, text and Markdown say `unknown`). Nothing is resampled, merged or relabelled. Comparing overlapping shard IDs is allowed because comparison does not merge counts.

Include/exclude paths, exact presence-rate thresholds and `--fail-on` reuse the same comparison algorithm as sample input. An unobserved field remains unknown; saved-baseline wrapper fields are never interpreted as sample fields. Exit codes remain **0** for a valid report without a selected gate, **1** for selected drift, **2** for invalid input/options or report failure. Both inputs must be named files. `--max-samples` and non-auto `--format` are rejected because the baselines already contain fixed observations. Baseline reports contain schema field names and aggregate counts, never original payload values.

## Development

The cumulative synthetic tests cover strict JSON rejection and value-free errors from the first version onward.
Later releases add special-key paths, missing/null/unobserved semantics, line errors, Markdown escaping,
stable reports, subprocess exit codes and baseline validation as those capabilities appear.
Run an independent diff review before release (see AGENTS.md). No production or user data is included.
Standard-library behavior was checked against the official [json](https://docs.python.org/3/library/json.html)
and [argparse](https://docs.python.org/3/library/argparse.html) documentation.

MIT licensed. Local sample inspection is not a full JSON Schema validator or a statistical production drift detector.
