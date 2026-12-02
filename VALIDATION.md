# Validation 1.4.0

New test added before implementation: `test_14_exclude_wins`.

Previous-source run failed as expected:

```text
test_14_exclude_wins (test_shapeledger.ShapeledgerTests.test_14_exclude_wins) ... FAIL

======================================================================
FAIL: test_14_exclude_wins (test_shapeledger.ShapeledgerTests.test_14_exclude_wins)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_shapeledger.py", line 123, in test_14_exclude_wins
    self.assertEqual(s.compare(a, b, includes=['$'], excludes=['$']), [])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Lists differ: [{'kind': 'field_added', 'path': '$/k:x'},[38 chars]xy'}] != []

First list contains 2 additional elements.
First extra element 0:
{'kind': 'field_added', 'path': '$/k:x'}

+ []
- [{'kind': 'field_added', 'path': '$/k:x'},
-  {'kind': 'field_added', 'path': '$/k:xy'}]

----------------------------------------------------------------------
Ran 1 test in 0.005s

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
test_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_bom_before_blank_jsonl_line) ... ok
test_markdown_bidi_controls_and_line_separators (test_shapeledger.ShapeledgerTests.test_markdown_bidi_controls_and_line_separators) ... ok
test_review_closed_stdout (test_shapeledger.ShapeledgerTests.test_review_closed_stdout) ... ok
test_review_invalid_utf8_physical_line (test_shapeledger.ShapeledgerTests.test_review_invalid_utf8_physical_line) ... ok
test_review_markdown_visible_and_encodable (test_shapeledger.ShapeledgerTests.test_review_markdown_visible_and_encodable) ... ok
test_review_stdin_utf8_bom_and_bad_bytes (test_shapeledger.ShapeledgerTests.test_review_stdin_utf8_bom_and_bad_bytes) ... ok
test_stdin_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_stdin_bom_before_blank_jsonl_line) ... ok

----------------------------------------------------------------------
Ran 21 tests in 4.647s

OK

```

Python: 3.14.7. All fixtures are synthetic. Fresh independent diff review remains required.
