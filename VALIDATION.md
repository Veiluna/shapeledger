# Validation 0.6.0

New test added before implementation: `test_06_null_is_present`.

Previous-source run failed as expected:

```text
test_06_null_is_present (test_shapeledger.ShapeledgerTests.test_06_null_is_present) ... ERROR

======================================================================
ERROR: test_06_null_is_present (test_shapeledger.ShapeledgerTests.test_06_null_is_present)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_shapeledger.py", line 77, in test_06_null_is_present
    self.assertEqual(node['nulls'], 1)
                     ~~~~^^^^^^^^^
KeyError: 'nulls'

----------------------------------------------------------------------
Ran 1 test in 0.003s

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
test_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_bom_before_blank_jsonl_line) ... ok
test_review_closed_stdout (test_shapeledger.ShapeledgerTests.test_review_closed_stdout) ... ok
test_review_invalid_utf8_physical_line (test_shapeledger.ShapeledgerTests.test_review_invalid_utf8_physical_line) ... ok

----------------------------------------------------------------------
Ran 9 tests in 1.755s

OK

```

Python: 3.14.7. All fixtures are synthetic. Fresh independent diff review remains required.
