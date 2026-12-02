# Validation 1.9.0

New test added before implementation: `test_19_merge_recounts_and_rejects_overlap`.

Previous-source run failed as expected:

```text
test_19_merge_recounts_and_rejects_overlap (test_shapeledger.ShapeledgerTests.test_19_merge_recounts_and_rejects_overlap) ... ERROR

======================================================================
ERROR: test_19_merge_recounts_and_rejects_overlap (test_shapeledger.ShapeledgerTests.test_19_merge_recounts_and_rejects_overlap)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_shapeledger.py", line 169, in test_19_merge_recounts_and_rejects_overlap
    result = s.merge_baselines([a, b], 'api')
             ^^^^^^^^^^^^^^^^^
AttributeError: module 'shapeledger' has no attribute 'merge_baselines'. Did you mean: 'write_baseline'?

----------------------------------------------------------------------
Ran 1 test in 0.004s

FAILED (errors=1)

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
test_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_bom_before_blank_jsonl_line) ... ok
test_extreme_decimal_exponent (test_shapeledger.ShapeledgerTests.test_extreme_decimal_exponent) ... ok
test_markdown_bidi_controls_and_line_separators (test_shapeledger.ShapeledgerTests.test_markdown_bidi_controls_and_line_separators) ... ok
test_review_atomic_save_never_clobbers (test_shapeledger.ShapeledgerTests.test_review_atomic_save_never_clobbers) ... ok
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
Ran 32 tests in 7.611s

OK (skipped=1)

```

Python: 3.14.7. All fixtures are synthetic. Fresh independent diff review remains required.
