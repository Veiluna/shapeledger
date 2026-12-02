# Actual cross-release CLI protocol validation

- v1.7 exported protocol 1; v1.10 read and compared it successfully (exit 0).
- v1.10 exported protocol 2; v1.8 and v1.9 rejected it safely (exit 2).
- Only synthetic samples were used.
