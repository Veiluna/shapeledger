# Validation 0.2.0

New test added before implementation: `test_02_jsonl_lines`.

Previous-source run failed as expected:

```text
test_02_jsonl_lines (test_shapeledger.ShapeledgerTests.test_02_jsonl_lines) ... FAIL

======================================================================
FAIL: test_02_jsonl_lines (test_shapeledger.ShapeledgerTests.test_02_jsonl_lines)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_shapeledger.py", line 49, in test_02_jsonl_lines
    self.assertIn('line 3', result.stderr)
    ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 'line 3' not found in 'shapeledger: input/report error: invalid JSON document\n'

----------------------------------------------------------------------
Ran 1 test in 0.149s

FAILED (failures=1)

```

Full cumulative suite after implementation:

```text
test_01_root_and_privacy (test_shapeledger.ShapeledgerTests.test_01_root_and_privacy) ... ok
test_02_jsonl_lines (test_shapeledger.ShapeledgerTests.test_02_jsonl_lines) ... ok
test_bom_before_blank_jsonl_line (test_shapeledger.ShapeledgerTests.test_bom_before_blank_jsonl_line) ... ok
test_review_closed_stdout (test_shapeledger.ShapeledgerTests.test_review_closed_stdout) ... ok
test_review_invalid_utf8_physical_line (test_shapeledger.ShapeledgerTests.test_review_invalid_utf8_physical_line) ... ok

----------------------------------------------------------------------
Ran 5 tests in 1.695s

OK

```

Python: 3.14.7. All fixtures are synthetic. Fresh independent diff review remains required.
