# shapeledger v3.9.0 candidate validation

The new regression failed against the previous candidate before implementation. The complete cumulative tests passed after implementation.

The complete cumulative suite ran on Python 3.11.17 and 3.14.7. Fatal-error Ruff lint passed. Single-file empty-directory CLI flows ran on both interpreters, including real profile → contract check → saved product, overwrite refusal, bad JSON and extra-field rejection. 3.x also exercised saved result regression analysis, rule-definition changes, malformed shards/counters/statuses and available exit gates.

- [MAJOR_CHECKS.json](MAJOR_CHECKS.json)
- [MAJOR_LINT.json](MAJOR_LINT.json)
- [MAJOR_E2E_PY311.json](MAJOR_E2E_PY311.json)
- [MAJOR_E2E_PY314.json](MAJOR_E2E_PY314.json)
- [ROUND2_DELTA.json](ROUND2_DELTA.json)
- [ROUND2_PY311.json](ROUND2_PY311.json)
- [ROUND2_PY314.json](ROUND2_PY314.json)

SHA256 `shapeledger.py`: `904c526cc22fa95de7bec8b41c4fadecc3edf45278fde12a34fbd2b4e960e7f8`. Private candidate only; independent review and publication have not been implied by these checks.
