> Historical v1.11 reference evidence; see VALIDATION.md and GROWTH_CHECKS.json for this candidate.

# CLI end-to-end evidence for 1.11.0

Actual Python 3.11.17; synthetic JSONL inputs only. After the review fix, the saved-baseline comparison was rerun and its JSON bytes still matched the saved fixture. The added old-mode stability regression also passed.

```json
{
  "python": "Python 3.11.17",
  "version": "shapeledger 1.11.0",
  "ast_and_added_line_whitespace": "passed",
  "valid_report_exit": 0,
  "selected_drift_exit": 1,
  "wrong_label_exit": 2,
  "saved_source_identity": "passed",
  "truncation_direction": "passed",
  "value_free_report": "passed",
  "text_markdown_json": "passed",
  "cli_sha256": "fea74dc9e92e848b8269f5e310d02d251cd5ad848f3880396aaf73cf9eb83b8f",
  "legacy_equivalent_export_stability": "passed: dedicated Python 3.11 cumulative CLI regression"
}
```

Before and after saved profiles each contain two samples. Before is not truncated; after is capped at two and truncated. Each source retains its own shard IDs.
