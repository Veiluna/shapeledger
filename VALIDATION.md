# Validation 0.1.0

New test added before implementation: `test_01_root_and_privacy`.

Previous-source run failed as expected:

```text
test_01_root_and_privacy (test_shapeledger.ShapeledgerTests.test_01_root_and_privacy) ... ERROR

======================================================================
ERROR: test_01_root_and_privacy (test_shapeledger.ShapeledgerTests.test_01_root_and_privacy)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_shapeledger.py", line 34, in test_01_root_and_privacy
    p = s.profile_values([{"token": "PRIVATE_SENTINEL"}])
        ^^^^^^^^^^^^^^^^
AttributeError: module 'shapeledger' has no attribute 'profile_values'

----------------------------------------------------------------------
Ran 1 test in 0.003s

FAILED (errors=1)

```

Full cumulative suite after implementation:

```text
test_01_root_and_privacy (test_shapeledger.ShapeledgerTests.test_01_root_and_privacy) ... ok
test_review_closed_stdout (test_shapeledger.ShapeledgerTests.test_review_closed_stdout) ... ok

----------------------------------------------------------------------
Ran 2 tests in 1.293s

OK

```

Python: 3.14.7. All fixtures are synthetic. Fresh independent diff review remains required.
