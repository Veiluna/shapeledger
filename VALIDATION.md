# Validation 0.5.0

New test added before implementation: `test_05_parent_denominators`.

Previous-source run failed as expected:

```text
test_05_parent_denominators (test_shapeledger.ShapeledgerTests.test_05_parent_denominators) ... ERROR

======================================================================
ERROR: test_05_parent_denominators (test_shapeledger.ShapeledgerTests.test_05_parent_denominators)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_shapeledger.py", line 71, in test_05_parent_denominators
    self.assertEqual((node['parent_objects'], node['missing'], node['presence']), (2, 1, .5))
                      ~~~~^^^^^^^^^^^^^^^^^^
KeyError: 'parent_objects'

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
test_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_bom_before_blank_jsonl_line) ... ok
test_review_closed_stdout (test_shapeledger.ShapeledgerTests.test_review_closed_stdout) ... ok
test_review_invalid_utf8_physical_line (test_shapeledger.ShapeledgerTests.test_review_invalid_utf8_physical_line) ... ok

----------------------------------------------------------------------
Ran 8 tests in 1.656s

OK

```

Python: 3.14.7. All fixtures are synthetic. Fresh independent diff review remains required.
