# Validation v1.29.0

The complete cumulative suite ran on actual Python 3.11.17 and current Python 3.14 during staging; the established hardlink test may skip under the OS sandbox. New inspection contracts cover deterministic aggregate-only output, positive/negative view predicates, empty/unknown evidence, baseline metadata, wrong-label rejection, and a real empty-directory single-file demo. The tests failed before the inspection API/command existed.

Built-in demo output is included as DEMO_OUTPUT.json; production inspect uses the same validator and aggregate analyzer. Python syntax, ruff fatal-error lint and no-dependency checks passed. Only introduced view algorithms are included in this version. Independent review remains required before release.
