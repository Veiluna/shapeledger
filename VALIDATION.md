# Validation 1.10.0

New test added before implementation: `test_20_sample_caps_and_disclosure`.

Previous-source run failed as expected:

```text
test_20_sample_caps_and_disclosure (test_shapeledger.ShapeledgerTests.test_20_sample_caps_and_disclosure) ... FAIL

======================================================================
FAIL: test_20_sample_caps_and_disclosure (test_shapeledger.ShapeledgerTests.test_20_sample_caps_and_disclosure)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_shapeledger.py", line 188, in test_20_sample_caps_and_disclosure
    self.assertEqual(result.returncode, 0, result.stderr)
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 2 != 0 : usage: shapeledger.py [-h] [--version] {compare,profile,merge} ...
shapeledger.py: error: unrecognized arguments: --max-samples 2


----------------------------------------------------------------------
Ran 1 test in 0.156s

FAILED (failures=1)

```

Full cumulative suite after implementation:

```text
test_01_root_and_privacy (test_shapeledger.ShapeledgerTests.test_01_root_and_privacy) ... ok
test_02_jsonl_lines (test_shapeledger.ShapeledgerTests.test_02_jsonl_lines) ... ok
test_03_nested_and_collision_safe_paths (test_shapeledger.ShapeledgerTests.test_03_nested_and_collision_safe_paths) ... ok
test_04_arrays (test_shapeledger.ShapeledgerTests.test_04_arrays) ... ok
test_05_parent_denominators (test_shapeledger.ShapeledgerTests.test_05_parent_denominators) ... ok
test_06_null_is_present (test_shapeledger.ShapeledgerTests.test_06_null_is_present) ... ok
test_07_type_set (test_shapeledger.ShapeledgerTests.test_07_type_set) ... ok
test_08_field_changes_need_observed_parent (test_shapeledger.ShapeledgerTests.test_08_field_changes_need_observed_parent) ... ok
test_09_type_additions_and_removals (test_shapeledger.ShapeledgerTests.test_09_type_additions_and_removals) ... ok
test_10_stable_json (test_shapeledger.ShapeledgerTests.test_10_stable_json) ... ok
test_11_markdown_escaping (test_shapeledger.ShapeledgerTests.test_11_markdown_escaping) ... ok
test_12_stdin_one_side (test_shapeledger.ShapeledgerTests.test_12_stdin_one_side) ... ok
test_13_include_prefix_boundary (test_shapeledger.ShapeledgerTests.test_13_include_prefix_boundary) ... ok
test_14_exclude_wins (test_shapeledger.ShapeledgerTests.test_14_exclude_wins) ... ok
test_15_presence_threshold (test_shapeledger.ShapeledgerTests.test_15_presence_threshold) ... ok
test_16_ci_exit_codes (test_shapeledger.ShapeledgerTests.test_16_ci_exit_codes) ... ok
test_17_value_free_baseline (test_shapeledger.ShapeledgerTests.test_17_value_free_baseline) ... ok
test_18_baseline_comparison_validation (test_shapeledger.ShapeledgerTests.test_18_baseline_comparison_validation) ... ok
test_19_merge_recounts_and_rejects_overlap (test_shapeledger.ShapeledgerTests.test_19_merge_recounts_and_rejects_overlap) ... ok
test_20_sample_caps_and_disclosure (test_shapeledger.ShapeledgerTests.test_20_sample_caps_and_disclosure) ... ok
test_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_bom_before_blank_jsonl_line) ... ok
test_extreme_decimal_exponent (test_shapeledger.ShapeledgerTests.test_extreme_decimal_exponent) ... ok
test_markdown_bidi_controls_and_line_separators (test_shapeledger.ShapeledgerTests.test_markdown_bidi_controls_and_line_separators) ... ok
test_multishard_baseline_cannot_retain_per_shard_cap (test_shapeledger.ShapeledgerTests.test_multishard_baseline_cannot_retain_per_shard_cap) ... ok
test_review_atomic_save_never_clobbers (test_shapeledger.ShapeledgerTests.test_review_atomic_save_never_clobbers) ... ok
test_review_cap_invalid_bytes_and_metadata (test_shapeledger.ShapeledgerTests.test_review_cap_invalid_bytes_and_metadata) ... ok
test_review_closed_stdout (test_shapeledger.ShapeledgerTests.test_review_closed_stdout) ... ok
test_review_exact_presence_threshold (test_shapeledger.ShapeledgerTests.test_review_exact_presence_threshold) ... ok
test_review_existing_hardlink_is_not_overwritten (test_shapeledger.ShapeledgerTests.test_review_existing_hardlink_is_not_overwritten) ... skipped 'OS sandbox does not permit creating hardlinks'
test_review_invalid_utf8_physical_line (test_shapeledger.ShapeledgerTests.test_review_invalid_utf8_physical_line) ... ok
test_review_markdown_visible_and_encodable (test_shapeledger.ShapeledgerTests.test_review_markdown_visible_and_encodable) ... ok
test_review_merge_save_preserves_inputs (test_shapeledger.ShapeledgerTests.test_review_merge_save_preserves_inputs) ... ok
test_review_stdin_utf8_bom_and_bad_bytes (test_shapeledger.ShapeledgerTests.test_review_stdin_utf8_bom_and_bad_bytes) ... ok
test_review_tilde_paths_and_baseline_stdin (test_shapeledger.ShapeledgerTests.test_review_tilde_paths_and_baseline_stdin) ... ok
test_stdin_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_stdin_bom_before_blank_jsonl_line) ... ok

----------------------------------------------------------------------
Ran 35 tests in 8.312s

OK (skipped=1)

```

Python: 3.14.7. All fixtures are synthetic. Fresh independent diff review remains required.
