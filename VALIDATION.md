# Validation 0.9.0

New test added before implementation: `test_09_type_additions_and_removals`.

Previous-source run failed as expected:

```text
test_09_type_additions_and_removals (test_shapeledger.ShapeledgerTests.test_09_type_additions_and_removals) ... FAIL

======================================================================
FAIL: test_09_type_additions_and_removals (test_shapeledger.ShapeledgerTests.test_09_type_additions_and_removals)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_shapeledger.py", line 94, in test_09_type_additions_and_removals
    self.assertEqual({(c['kind'], c.get('type')) for c in result}, {('type_removed', 'boolean'), ('type_added', 'number')})
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Items in the second set but not the first:
('type_removed', 'boolean')
('type_added', 'number')

----------------------------------------------------------------------
Ran 1 test in 0.004s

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
test_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_bom_before_blank_jsonl_line) ... ok
test_review_closed_stdout (test_shapeledger.ShapeledgerTests.test_review_closed_stdout) ... ok
test_review_invalid_utf8_physical_line (test_shapeledger.ShapeledgerTests.test_review_invalid_utf8_physical_line) ... ok

----------------------------------------------------------------------
Ran 12 tests in 2.261s

OK

```

Python: 3.14.7. All fixtures are synthetic. Fresh independent diff review remains required.
