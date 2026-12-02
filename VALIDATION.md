# Validation 1.11.0

- Actual Python 3.11.17: 39 cumulative tests ran, 38 passed and one skipped because the OS sandbox does not permit creating hardlinks. The existing exclusive-output tests otherwise passed. No hardlink behavior is claimed as tested in this environment.
- Three new saved-baseline tests failed before implementation. They cover both complete validators, required same dataset label, malformed objects/counters/schemas on either side, sample-wrapper confusion, source schemas/shards, legacy unknown truncation, merged truncated observations, null versus unobserved fields, existing presence thresholds/filters/gates and explicit 0/1/2 exits.
- Minimum-runtime end-to-end: profile both synthetic JSONL sources, cap only the after baseline, compare the two saved baselines in text/JSON/Markdown, preserve each side's label/shards and truncation, and omit payload values. Valid report exit 0; selected type drift exit 1; wrong expected label exit 2. Version reports shapeledger 1.11.0. Python AST and added-line whitespace checks passed.
- No dependencies added; MIT license retained unchanged. Independent fresh-session diff review is still required before publication.

Workspace evidence: .portfolio-qa/v1.11/shapeledger-red.txt, shapeledger-python311.txt, cli-e2e.json and shapeledger-saved-report.*. E2E_VALIDATION.md and PYTHON311_VALIDATION.md contain the current candidate's evidence; PROTOCOL_VALIDATION.md labels inherited cross-release evidence separately.

Review regression: sources metadata is emitted only by --against-baseline. A new real-CLI test independently exports two equivalent baselines with different shard IDs and checks byte-identical JSON in the earlier --baseline mode. It failed before the fix (shapeledger-stability-review-red.txt). The cumulative suite then passed on Python 3.11.17, with the same one hardlink skip.
